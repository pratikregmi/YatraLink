"""Ports of the reviews feature."""

from typing import Protocol

from app.domain.models import Booking, Review


class Reviews(Protocol):
    def get(self, review_id: int) -> Review | None: ...

    def get_by_booking(self, booking_id: int) -> Review | None: ...

    def list_for_provider(self, provider_id: int) -> list[Review]: ...

    def average_for_provider(self, provider_id: int) -> float | None: ...


class ReviewableBookings(Protocol):
    def get(self, booking_id: int) -> Booking | None: ...
