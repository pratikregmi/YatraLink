"""Composition for the experiences feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.mail.wiring import build_notifier
from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.core.ports import Notifier
from app.features.admin.repository import AuditLogRepository
from app.features.experiences.repository import ExperienceBookingRepository, ExperienceRepository
from app.features.experiences.service import ExperienceService
from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.providers.repository import ProviderRepository
from app.features.verifications.wiring import build_verification_service


def build_experience_service(db: Session, *, notifier: Notifier | None = None, today=None) -> ExperienceService:
    extra = {'today': today} if today is not None else {}
    return ExperienceService(
        uow=SqlAlchemyUnitOfWork(db),
        experiences=ExperienceRepository(db),
        bookings=ExperienceBookingRepository(db),
        providers=ProviderRepository(db),
        trust=build_verification_service(db),
        destinations=StaticDestinationCatalog(),
        notifier=notifier or build_notifier(),
        audit=AuditLogRepository(db),
        **extra,
    )


def get_experience_service(db: Session = Depends(get_db)) -> ExperienceService:
    return build_experience_service(db)
