"""Booking persistence and overlap queries."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.domain.models import Booking, BookingStatus


class BookingRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, booking_id: int) -> Booking | None:
        return self.db.query(Booking).filter(Booking.id == booking_id).first()

    def list_for_tourist(self, tourist_id: int) -> list[Booking]:
        return self.db.query(Booking).filter(Booking.tourist_id == tourist_id).order_by(Booking.id.desc()).all()

    def list_for_provider(self, provider_id: int) -> list[Booking]:
        return self.db.query(Booking).filter(Booking.provider_id == provider_id).order_by(Booking.id.desc()).all()

    def accepted_overlap(
        self,
        provider_id: int,
        start_date: datetime,
        end_date: datetime,
        *,
        exclude_booking_id: int | None = None,
        lock_provider: bool = False,
    ) -> Booking | None:
        if lock_provider:
            self.db.query(Booking).filter(Booking.provider_id == provider_id).with_for_update().all()
        query = self.db.query(Booking).filter(
            Booking.provider_id == provider_id,
            Booking.status == BookingStatus.ACCEPTED,
            Booking.start_date < end_date,
            Booking.end_date > start_date,
        )
        if exclude_booking_id is not None:
            query = query.filter(Booking.id != exclude_booking_id)
        return query.first()

    def list_all(self) -> list[Booking]:
        return self.db.query(Booking).order_by(Booking.id.desc()).all()
