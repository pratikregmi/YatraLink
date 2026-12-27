"""SQLAlchemy adapters for the experiences ports."""

from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.domain.models import (
    Experience,
    ExperienceBooking,
    ExperienceBookingStatus,
    ExperienceCategory,
    ExperienceStatus,
    Provider,
)


def _with_owner(query):
    return query.options(joinedload(Experience.provider).joinedload(Provider.user))


class ExperienceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, experience_id: int) -> Experience | None:
        return _with_owner(self.db.query(Experience)).filter(Experience.id == experience_id).first()

    def list_public(self, *, destination_slug: str | None = None, category: ExperienceCategory | None = None) -> list[Experience]:
        query = _with_owner(self.db.query(Experience)).filter(
            Experience.status == ExperienceStatus.APPROVED,
            Experience.is_active.is_(True),
            Experience.hidden_by_admin.is_(False),
        )
        if destination_slug:
            query = query.filter(Experience.destination_slug == destination_slug)
        if category is not None:
            query = query.filter(Experience.category == category)
        return query.order_by(Experience.price_per_person, Experience.id).all()

    def list_for_provider(self, provider_id: int) -> list[Experience]:
        return _with_owner(self.db.query(Experience)).filter(Experience.provider_id == provider_id).order_by(Experience.id.desc()).all()

    def list_all(self) -> list[Experience]:
        return _with_owner(self.db.query(Experience)).order_by(Experience.id.desc()).all()

    def list_waiting(self) -> list[Experience]:
        return (
            _with_owner(self.db.query(Experience))
            .filter(Experience.status == ExperienceStatus.PENDING)
            .order_by(Experience.submitted_at, Experience.id)
            .all()
        )


class ExperienceBookingRepository:
    def __init__(self, db: Session):
        self.db = db

    def _query(self):
        return self.db.query(ExperienceBooking).options(
            joinedload(ExperienceBooking.experience).joinedload(Experience.provider).joinedload(Provider.user),
            joinedload(ExperienceBooking.tourist),
        )

    def get(self, booking_id: int) -> ExperienceBooking | None:
        return self._query().filter(ExperienceBooking.id == booking_id).first()

    def list_all(self) -> list[ExperienceBooking]:
        return self._query().order_by(ExperienceBooking.id.desc()).all()

    def list_for_tourist(self, tourist_id: int) -> list[ExperienceBooking]:
        return self._query().filter(ExperienceBooking.tourist_id == tourist_id).order_by(ExperienceBooking.id.desc()).all()

    def list_for_provider(self, provider_id: int) -> list[ExperienceBooking]:
        return (
            self._query()
            .join(Experience, ExperienceBooking.experience_id == Experience.id)
            .filter(Experience.provider_id == provider_id)
            .order_by(ExperienceBooking.id.desc())
            .all()
        )

    def accepted_people(
        self, experience_id: int, day: date, *, exclude_booking_id: int | None = None, lock_experience: bool = False,
    ) -> int:
        if lock_experience:
            # Serialises accepts for one experience on Postgres; SQLite ignores FOR UPDATE.
            self.db.query(Experience).filter(Experience.id == experience_id).with_for_update().first()
        query = self.db.query(func.coalesce(func.sum(ExperienceBooking.people), 0)).filter(
            ExperienceBooking.experience_id == experience_id,
            ExperienceBooking.day == day,
            ExperienceBooking.status == ExperienceBookingStatus.ACCEPTED,
        )
        if exclude_booking_id is not None:
            query = query.filter(ExperienceBooking.id != exclude_booking_id)
        return int(query.scalar() or 0)

    def open_request(self, experience_id: int, tourist_id: int, day: date) -> ExperienceBooking | None:
        return (
            self.db.query(ExperienceBooking)
            .filter(
                ExperienceBooking.experience_id == experience_id,
                ExperienceBooking.tourist_id == tourist_id,
                ExperienceBooking.day == day,
                ExperienceBooking.status.in_([ExperienceBookingStatus.REQUESTED, ExperienceBookingStatus.ACCEPTED]),
            )
            .first()
        )
