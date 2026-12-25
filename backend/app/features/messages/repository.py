"""SQLAlchemy adapters for the messages ports."""

from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.domain.models import Conversation, ConversationMessage, Provider


def _with_people(query):
    return query.options(joinedload(Conversation.tourist), joinedload(Conversation.provider).joinedload(Provider.user))


class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, conversation_id: int) -> Conversation | None:
        return self.db.scalars(_with_people(select(Conversation)).where(Conversation.id == conversation_id)).first()

    def find(self, tourist_user_id: int, provider_id: int) -> Conversation | None:
        query = select(Conversation).where(Conversation.tourist_user_id == tourist_user_id, Conversation.provider_id == provider_id)
        return self.db.scalars(_with_people(query)).first()

    def list_for(self, *, tourist_user_id: int, provider_id: int | None, limit: int = 100) -> list[Conversation]:
        mine = Conversation.tourist_user_id == tourist_user_id
        if provider_id is not None:
            mine = or_(mine, Conversation.provider_id == provider_id)
        query = (
            _with_people(select(Conversation))
            .where(mine, Conversation.last_message_at.is_not(None))
            .order_by(Conversation.last_message_at.desc(), Conversation.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(query).unique())


class MessageRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, message_id: int) -> ConversationMessage | None:
        query = (
            select(ConversationMessage)
            .options(
                joinedload(ConversationMessage.sender),
                joinedload(ConversationMessage.conversation).joinedload(Conversation.tourist),
                joinedload(ConversationMessage.conversation).joinedload(Conversation.provider).joinedload(Provider.user),
            )
            .where(ConversationMessage.id == message_id)
        )
        return self.db.scalars(query).first()

    def list_for(self, conversation_id: int) -> list[ConversationMessage]:
        query = (
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.created_at, ConversationMessage.id)
        )
        return list(self.db.scalars(query))

    def last_in(self, conversation_id: int) -> ConversationMessage | None:
        query = (
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.created_at.desc(), ConversationMessage.id.desc())
            .limit(1)
        )
        return self.db.scalars(query).first()

    def count_unread(self, conversation_id: int, *, reader_user_id: int, since: datetime | None) -> int:
        query = select(func.count()).select_from(ConversationMessage).where(
            ConversationMessage.conversation_id == conversation_id,
            ConversationMessage.sender_user_id != reader_user_id,
        )
        if since is not None:
            query = query.where(ConversationMessage.created_at > since)
        return self.db.scalar(query) or 0

    def count_by_sender_since(self, user_id: int, since: datetime) -> int:
        query = select(func.count()).select_from(ConversationMessage).where(
            ConversationMessage.sender_user_id == user_id,
            ConversationMessage.created_at >= since,
        )
        return self.db.scalar(query) or 0

    def list_reported(self, *, include_removed: bool = False, limit: int = 200) -> list[ConversationMessage]:
        query = (
            select(ConversationMessage)
            .options(
                joinedload(ConversationMessage.sender),
                joinedload(ConversationMessage.conversation).joinedload(Conversation.tourist),
                joinedload(ConversationMessage.conversation).joinedload(Conversation.provider).joinedload(Provider.user),
            )
            .where(ConversationMessage.reported_at.is_not(None))
        )
        if not include_removed:
            query = query.where(ConversationMessage.removed_at.is_(None))
        return list(self.db.scalars(query.order_by(ConversationMessage.reported_at.desc()).limit(limit)))
