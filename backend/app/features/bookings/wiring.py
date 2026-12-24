"""Composition for the bookings feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.mail.wiring import build_notifier
from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.core.ports import Notifier
from app.features.bookings.repository import BookingRepository
from app.features.bookings.service import BookingService
from app.features.providers.availability_repository import AvailabilityRepository
from app.features.providers.repository import ProviderRepository


def build_booking_service(db: Session, *, notifier: Notifier | None = None) -> BookingService:
    return BookingService(
        uow=SqlAlchemyUnitOfWork(db),
        bookings=BookingRepository(db),
        providers=ProviderRepository(db),
        availability=AvailabilityRepository(db),
        notifier=notifier or build_notifier(),
    )


def get_booking_service(db: Session = Depends(get_db)) -> BookingService:
    return build_booking_service(db)
