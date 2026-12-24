"""Composition for the rentals feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.mail.wiring import build_notifier
from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.core.ports import Notifier
from app.features.admin.repository import AuditLogRepository
from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.providers.repository import ProviderRepository
from app.features.rentals.repository import ReservationRepository, VehicleRepository
from app.features.rentals.service import RentalService
from app.features.verifications.wiring import build_verification_service


def build_rental_service(db: Session, *, notifier: Notifier | None = None, today=None) -> RentalService:
    extra = {'today': today} if today is not None else {}
    return RentalService(
        uow=SqlAlchemyUnitOfWork(db),
        vehicles=VehicleRepository(db),
        reservations=ReservationRepository(db),
        providers=ProviderRepository(db),
        trust=build_verification_service(db),
        destinations=StaticDestinationCatalog(),
        notifier=notifier or build_notifier(),
        audit=AuditLogRepository(db),
        **extra,
    )


def get_rental_service(db: Session = Depends(get_db)) -> RentalService:
    return build_rental_service(db)
