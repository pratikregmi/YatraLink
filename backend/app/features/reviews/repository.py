"""Review persistence and aggregate queries."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domain.models import Review


class ReviewRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_booking(self, booking_id: int) -> Review | None:
        return self.db.query(Review).filter(Review.booking_id == booking_id).first()

    def list_for_provider(self, provider_id: int) -> list[Review]:
        return (
            self.db.query(Review)
            .filter(Review.provider_id == provider_id, Review.is_hidden.is_(False))
            .order_by(Review.id.desc())
            .all()
        )

    def average_for_provider(self, provider_id: int) -> float | None:
        value = (
            self.db.query(func.avg(Review.rating))
            .filter(Review.provider_id == provider_id, Review.is_hidden.is_(False))
            .scalar()
        )
        return float(value) if value is not None else None

    def get(self, review_id: int) -> Review | None:
        return self.db.query(Review).filter(Review.id == review_id).first()
