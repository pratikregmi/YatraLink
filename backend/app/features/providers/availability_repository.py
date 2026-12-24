"""Provider availability persistence operations."""

from datetime import date

from sqlalchemy.orm import Session

from app.domain.models import ProviderAvailability


class AvailabilityRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_provider(self, provider_id: int, start: date | None = None, end: date | None = None) -> list[ProviderAvailability]:
        query = self.db.query(ProviderAvailability).filter(ProviderAvailability.provider_id == provider_id)
        if start is not None:
            query = query.filter(ProviderAvailability.day >= start)
        if end is not None:
            query = query.filter(ProviderAvailability.day <= end)
        return query.order_by(ProviderAvailability.day).all()

    def get_for_day(self, provider_id: int, day: date) -> ProviderAvailability | None:
        return (
            self.db.query(ProviderAvailability)
            .filter(
                ProviderAvailability.provider_id == provider_id,
                ProviderAvailability.day == day,
            )
            .first()
        )

    def add(self, availability: ProviderAvailability) -> ProviderAvailability:
        self.db.add(availability)
        self.db.flush()
        return availability
