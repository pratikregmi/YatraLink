"""Composition for the messages feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.mail.wiring import build_notifier
from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.core.ports import Notifier
from app.features.admin.repository import AuditLogRepository
from app.features.messages.repository import ConversationRepository, MessageRepository
from app.features.messages.service import MessageService
from app.features.providers.repository import ProviderRepository


def build_message_service(db: Session, *, notifier: Notifier | None = None, now=None) -> MessageService:
    extra = {'now': now} if now is not None else {}
    return MessageService(
        uow=SqlAlchemyUnitOfWork(db),
        conversations=ConversationRepository(db),
        messages=MessageRepository(db),
        providers=ProviderRepository(db),
        notifier=notifier or build_notifier(),
        audit=AuditLogRepository(db),
        **extra,
    )


def get_message_service(db: Session = Depends(get_db)) -> MessageService:
    return build_message_service(db)
