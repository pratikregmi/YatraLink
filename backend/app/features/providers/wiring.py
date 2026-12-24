"""Composition for the providers feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.mail.wiring import build_notifier
from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.core.ports import Notifier
from app.features.admin.repository import AuditLogRepository
from app.features.providers.availability_repository import AvailabilityRepository
from app.features.providers.repository import ProviderRepository
from app.features.providers.service import ProviderService


def build_provider_service(db: Session, *, notifier: Notifier | None = None) -> ProviderService:
    return ProviderService(
        uow=SqlAlchemyUnitOfWork(db),
        providers=ProviderRepository(db),
        availability=AvailabilityRepository(db),
        audit_logs=AuditLogRepository(db),
        notifier=notifier or build_notifier(),
    )


def get_provider_service(db: Session = Depends(get_db)) -> ProviderService:
    return build_provider_service(db)
