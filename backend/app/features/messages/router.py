"""HTTP adapter for traveler and provider messages (mounted under /messages)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.clock import to_utc_datetime
from app.core.errors import ApplicationError
from app.domain.models import Conversation, ConversationMessage, User
from app.features.auth.dependencies import get_current_user, require_admin
from app.features.messages.schemas import (
    AdminReportedMessageResponse,
    ConversationStartRequest,
    ConversationSummaryResponse,
    MessageCreateRequest,
    MessageResponse,
    OtherParty,
    ThreadResponse,
    UnreadCountResponse,
)
from app.features.messages.service import ConversationSummary, MessageService, Thread
from app.features.messages.wiring import get_message_service

router = APIRouter()
admin_router = APIRouter()


def _fail(error: ApplicationError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.detail)


def _other(conversation: Conversation, viewer_is_tourist: bool) -> OtherParty:
    if viewer_is_tourist:
        provider = conversation.provider
        return OtherParty(
            name=provider.user.full_name if provider and provider.user else 'Former provider',
            role='provider',
            provider_id=provider.id if provider else None,
            category=provider.category.value if provider else None,
        )
    tourist = conversation.tourist
    return OtherParty(name=tourist.full_name if tourist else 'Former traveler', role='traveler')


def _message(message: ConversationMessage, viewer: User) -> MessageResponse:
    return MessageResponse(
        id=message.id,
        body=None if message.is_removed else message.body,
        mine=message.sender_user_id == viewer.id,
        removed=message.is_removed,
        # Only the person who reported a message is told it was reported.
        reported=message.reported_at is not None and message.reported_by_user_id == viewer.id,
        created_at=to_utc_datetime(message.created_at),
    )


def _thread(thread: Thread, viewer: User) -> ThreadResponse:
    return ThreadResponse(
        id=thread.conversation.id,
        other=_other(thread.conversation, thread.viewer_is_tourist),
        messages=[_message(message, viewer) for message in thread.messages],
        can_send=thread.can_send,
        closed_reason=thread.closed_reason,
    )


def _summary(summary: ConversationSummary, viewer: User) -> ConversationSummaryResponse:
    last = summary.last_message
    preview = None
    if last is not None:
        preview = 'Message removed by YatraOne' if last.is_removed else last.body[:160]
    return ConversationSummaryResponse(
        id=summary.conversation.id,
        other=_other(summary.conversation, summary.viewer_is_tourist),
        last_message=preview,
        last_message_mine=last is not None and last.sender_user_id == viewer.id,
        last_message_at=to_utc_datetime(summary.conversation.last_message_at),
        unread=summary.unread,
    )


@router.get('/conversations', response_model=list[ConversationSummaryResponse])
def inbox(
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
) -> list[ConversationSummaryResponse]:
    return [_summary(summary, current_user) for summary in service.inbox(current_user)]


@router.get('/unread-count', response_model=UnreadCountResponse)
def unread_count(
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
) -> UnreadCountResponse:
    return UnreadCountResponse(unread=service.unread_total(current_user))


@router.post('/conversations', response_model=ThreadResponse, status_code=status.HTTP_201_CREATED)
def start_conversation(
    payload: ConversationStartRequest,
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
) -> ThreadResponse:
    try:
        return _thread(service.start(current_user, payload.provider_id, payload.body), current_user)
    except ApplicationError as error:
        raise _fail(error) from error


@router.get('/conversations/{conversation_id}', response_model=ThreadResponse)
def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
) -> ThreadResponse:
    try:
        return _thread(service.thread(conversation_id, current_user), current_user)
    except ApplicationError as error:
        raise _fail(error) from error


@router.post('/conversations/{conversation_id}/messages', response_model=ThreadResponse, status_code=status.HTTP_201_CREATED)
def send_message(
    conversation_id: int,
    payload: MessageCreateRequest,
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
) -> ThreadResponse:
    try:
        return _thread(service.send(conversation_id, current_user, payload.body), current_user)
    except ApplicationError as error:
        raise _fail(error) from error


@router.post('/{message_id}/report', status_code=status.HTTP_204_NO_CONTENT)
def report_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
) -> None:
    try:
        service.report(message_id, current_user)
    except ApplicationError as error:
        raise _fail(error) from error


# ---------- admin (mounted at /admin/messages) ----------


def _reported(message: ConversationMessage) -> AdminReportedMessageResponse:
    conversation = message.conversation
    reporter = None
    if message.reported_by_user_id is not None:
        if conversation.tourist and conversation.tourist.id == message.reported_by_user_id:
            reporter = conversation.tourist.full_name
        elif conversation.provider and conversation.provider.user and conversation.provider.user.id == message.reported_by_user_id:
            reporter = conversation.provider.user.full_name
    return AdminReportedMessageResponse(
        id=message.id,
        conversation_id=conversation.id,
        body=None if message.is_removed else message.body,
        removed=message.is_removed,
        sender_name=message.sender.full_name,
        sender_email=message.sender.email,
        sender_role=message.sender.role.value,
        reported_by_name=reporter,
        traveler_name=conversation.tourist.full_name if conversation.tourist else '',
        provider_name=conversation.provider.user.full_name if conversation.provider and conversation.provider.user else '',
        created_at=to_utc_datetime(message.created_at),
        reported_at=to_utc_datetime(message.reported_at),
        removed_at=to_utc_datetime(message.removed_at),
    )


@admin_router.get('/reported', response_model=list[AdminReportedMessageResponse])
def reported_messages(
    include_removed: bool = Query(default=False),
    _: User = Depends(require_admin),
    service: MessageService = Depends(get_message_service),
) -> list[AdminReportedMessageResponse]:
    return [_reported(message) for message in service.reported(include_removed=include_removed)]


@admin_router.post('/{message_id}/remove', response_model=AdminReportedMessageResponse)
def remove_message(
    message_id: int,
    admin: User = Depends(require_admin),
    service: MessageService = Depends(get_message_service),
) -> AdminReportedMessageResponse:
    try:
        return _reported(service.remove(message_id, admin))
    except ApplicationError as error:
        raise _fail(error) from error


@admin_router.post('/{message_id}/dismiss', response_model=AdminReportedMessageResponse)
def dismiss_report(
    message_id: int,
    admin: User = Depends(require_admin),
    service: MessageService = Depends(get_message_service),
) -> AdminReportedMessageResponse:
    try:
        return _reported(service.dismiss_report(message_id, admin))
    except ApplicationError as error:
        raise _fail(error) from error
