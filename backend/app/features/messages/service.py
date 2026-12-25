"""Private messages between travelers and providers. Framework-free: storage comes in through ports.

Travelers start a thread with an approved provider; the provider replies. Only the two people
in a thread can read it. Administrators see a message only when one of them reports it.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.core.clock import to_utc_datetime, utc_now
from app.core.errors import ApplicationError
from app.core.ports import Notifier, UnitOfWork
from app.domain.models import Conversation, ConversationMessage, ProviderStatus, User, UserRole
from app.features.admin.ports import AuditLog
from app.features.messages.ports import Conversations, MessageProviders, Messages

MAX_MESSAGE_LENGTH = 2000
MESSAGE_BURST = 20
MESSAGE_WINDOW = timedelta(minutes=10)
# A new email goes out for a reply, or when a sender writes again after this quiet time.
NOTIFY_AFTER = timedelta(minutes=30)


@dataclass
class ConversationSummary:
    conversation: Conversation
    viewer_is_tourist: bool
    last_message: ConversationMessage | None
    unread: int


@dataclass
class Thread:
    conversation: Conversation
    viewer_is_tourist: bool
    messages: list[ConversationMessage]
    can_send: bool
    closed_reason: str


def clean_message(text: str) -> str:
    lines = [line.rstrip() for line in (text or '').replace('\r\n', '\n').strip().split('\n')]
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(lines))


class MessageService:
    def __init__(
        self,
        *,
        uow: UnitOfWork,
        conversations: Conversations,
        messages: Messages,
        providers: MessageProviders,
        notifier: Notifier,
        audit: AuditLog,
        now: Callable[[], datetime] = utc_now,
    ):
        self.uow = uow
        self.conversations = conversations
        self.messages = messages
        self.providers = providers
        self.notifier = notifier
        self.audit = audit
        self.now = now

    # ---------- helpers ----------

    @staticmethod
    def _side(conversation: Conversation, user: User) -> bool | None:
        """True for the traveler, False for the provider, None for anyone else."""
        if conversation.tourist_user_id == user.id:
            return True
        if conversation.provider is not None and conversation.provider.user_id == user.id:
            return False
        return None

    def _mine(self, conversation_id: int, user: User) -> tuple[Conversation, bool]:
        conversation = self.conversations.get(conversation_id)
        side = self._side(conversation, user) if conversation is not None else None
        if conversation is None or side is None:
            # Someone else's thread answers exactly like a missing one.
            raise ApplicationError('Conversation not found', 404)
        return conversation, side

    @staticmethod
    def _closed_reason(conversation: Conversation) -> str:
        provider = conversation.provider
        if provider is None or provider.status != ProviderStatus.APPROVED or not provider.user or not provider.user.is_active:
            return 'This provider isn’t taking messages on YatraOne right now.'
        if conversation.tourist is None or not conversation.tourist.is_active:
            return 'This traveler’s account is no longer active.'
        return ''

    @staticmethod
    def _text(body: str) -> str:
        text = clean_message(body)
        if not text:
            raise ApplicationError('Write a message first.', 422)
        if len(text) > MAX_MESSAGE_LENGTH:
            raise ApplicationError(f'Keep messages under {MAX_MESSAGE_LENGTH} characters.', 422)
        return text

    def _post(self, conversation: Conversation, sender: User, text: str, *, sender_is_tourist: bool) -> None:
        if self.messages.count_by_sender_since(sender.id, self.now() - MESSAGE_WINDOW) >= MESSAGE_BURST:
            raise ApplicationError('You’re sending messages quickly. Wait a few minutes and try again.', 429)
        previous = self.messages.last_in(conversation.id) if conversation.id else None
        now = self.now()
        message = ConversationMessage(conversation_id=conversation.id, sender_user_id=sender.id, body=text, created_at=now)
        self.uow.add(message)
        conversation.last_message_at = now
        # Writing counts as reading everything before it.
        if sender_is_tourist:
            conversation.tourist_last_read_at = now
        else:
            conversation.provider_last_read_at = now
        self.uow.commit()

        quiet = previous is None or to_utc_datetime(previous.created_at) <= to_utc_datetime(now) - NOTIFY_AFTER
        if previous is None or previous.sender_user_id != sender.id or quiet:
            recipient = conversation.provider.user if sender_is_tourist else conversation.tourist
            self.notifier.message_received(conversation, sender=sender, recipient=recipient, preview=text)

    def _thread(self, conversation: Conversation, side: bool) -> Thread:
        reason = self._closed_reason(conversation)
        return Thread(conversation, side, self.messages.list_for(conversation.id), can_send=not reason, closed_reason=reason)

    # ---------- travelers and providers ----------

    def start(self, tourist: User, provider_id: int, body: str) -> Thread:
        if tourist.role != UserRole.TOURIST:
            raise ApplicationError('Only traveler accounts can start a conversation with a guide.', 403)
        provider = self.providers.get_by_id(provider_id, approved_only=True)
        if provider is None or provider.user is None or not provider.user.is_active:
            raise ApplicationError('Guide not found', 404)
        if provider.user_id == tourist.id:
            raise ApplicationError('You can’t message yourself.', 422)
        text = self._text(body)
        conversation = self.conversations.find(tourist.id, provider.id)
        if conversation is None:
            conversation = Conversation(tourist_user_id=tourist.id, provider_id=provider.id, created_at=self.now())
            self.uow.add(conversation)
            self.uow.flush()
            conversation = self.conversations.get(conversation.id)
        self._post(conversation, tourist, text, sender_is_tourist=True)
        return self._thread(conversation, True)

    def send(self, conversation_id: int, user: User, body: str) -> Thread:
        conversation, side = self._mine(conversation_id, user)
        reason = self._closed_reason(conversation)
        if reason:
            raise ApplicationError(reason, 409)
        self._post(conversation, user, self._text(body), sender_is_tourist=side)
        return self._thread(conversation, side)

    def thread(self, conversation_id: int, user: User) -> Thread:
        conversation, side = self._mine(conversation_id, user)
        if side:
            conversation.tourist_last_read_at = self.now()
        else:
            conversation.provider_last_read_at = self.now()
        self.uow.commit()
        return self._thread(conversation, side)

    def inbox(self, user: User) -> list[ConversationSummary]:
        provider = self.providers.get_by_user_id(user.id)
        summaries = []
        for conversation in self.conversations.list_for(tourist_user_id=user.id, provider_id=provider.id if provider else None):
            side = self._side(conversation, user)
            if side is None:
                continue
            since = conversation.tourist_last_read_at if side else conversation.provider_last_read_at
            summaries.append(
                ConversationSummary(
                    conversation=conversation,
                    viewer_is_tourist=side,
                    last_message=self.messages.last_in(conversation.id),
                    unread=self.messages.count_unread(conversation.id, reader_user_id=user.id, since=since),
                )
            )
        return summaries

    def unread_total(self, user: User) -> int:
        return sum(summary.unread for summary in self.inbox(user))

    def report(self, message_id: int, user: User) -> None:
        message = self.messages.get(message_id)
        side = self._side(message.conversation, user) if message is not None else None
        if message is None or side is None or message.is_removed:
            raise ApplicationError('Message not found', 404)
        if message.sender_user_id == user.id:
            raise ApplicationError('You can’t report your own message.', 422)
        if message.reported_at is None:
            message.reported_at = self.now()
            message.reported_by_user_id = user.id
            self.uow.commit()

    # ---------- administrators ----------

    def reported(self, *, include_removed: bool = False) -> list[ConversationMessage]:
        return self.messages.list_reported(include_removed=include_removed)

    def remove(self, message_id: int, admin: User) -> ConversationMessage:
        message = self.messages.get(message_id)
        if message is None or message.reported_at is None:
            # Administrators act only on reported messages.
            raise ApplicationError('Reported message not found', 404)
        if not message.is_removed:
            message.body = ''
            message.removed_at = self.now()
            message.removed_by_user_id = admin.id
            self.audit.add(admin.id, 'message.removed', message.sender_user_id, {'message_id': message.id})
            self.uow.commit()
        return message

    def dismiss_report(self, message_id: int, admin: User) -> ConversationMessage:
        message = self.messages.get(message_id)
        if message is None or message.reported_at is None or message.is_removed:
            raise ApplicationError('Reported message not found', 404)
        message.reported_at = None
        message.reported_by_user_id = None
        self.audit.add(admin.id, 'message.report_dismissed', message.sender_user_id, {'message_id': message.id})
        self.uow.commit()
        return message
