"""Review business rules and provider rating aggregates."""

from app.application.exceptions import ApplicationError
from app.infrastructure.repositories.booking_repository import BookingRepository
from app.infrastructure.repositories.review_repository import ReviewRepository
from app.models import BookingStatus, Review, User


class ReviewService:
    def __init__(self, db):
        self.db = db
        self.bookings = BookingRepository(db)
        self.reviews = ReviewRepository(db)

    def create(self, *, tourist: User, provider_id: int, booking_id: int, rating: int, comment: str | None) -> Review:
        booking = self.bookings.get(booking_id)
        if booking is None or booking.tourist_id != tourist.id or booking.provider_id != provider_id:
            raise ApplicationError('Booking not found', 404)
        if booking.status != BookingStatus.COMPLETED:
            raise ApplicationError('Only completed bookings can be reviewed', 409)
        if self.reviews.get_by_booking(booking_id) is not None:
            raise ApplicationError('This booking has already been reviewed', 409)
        review = Review(
            booking_id=booking.id,
            tourist_id=tourist.id,
            provider_id=booking.provider_id,
            rating=rating,
            comment=comment.strip() if comment else None,
        )
        self.db.add(review)
        self.db.commit()
        self.db.refresh(review)
        return review

    def list_for_provider(self, provider_id: int) -> tuple[list[Review], float | None]:
        return self.reviews.list_for_provider(provider_id), self.reviews.average_for_provider(provider_id)

    def hide(self, *, review_id: int, hidden: bool = True) -> Review:
        review = self.reviews.get(review_id)
        if review is None:
            raise ApplicationError('Review not found', 404)
        review.is_hidden = hidden
        self.db.commit()
        self.db.refresh(review)
        return review
