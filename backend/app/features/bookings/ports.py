"""Ports of the bookings feature."""

from datetime import date, datetime
from typing import Protocol

from app.domain.models import Booking, Provider, ProviderAvailability


class Bookings(Protocol):
    def get(self, booking_id: int) -> Booking | None: ...

    def list_all(self) -> list[Booking]: ...

    def list_for_tourist(self, tourist_id: int) -> list[Booking]: ...

    def list_for_provider(self, provider_id: int) -> list[Booking]: ...

    def accepted_overlap(
        self,
        provider_id: int,
        start_date: datetime,
        end_date: datetime,
        *,
        exclude_booking_id: int | None = None,
        lock_provider: bool = False,
    ) -> Booking | None: ...


class BookableProviders(Protocol):
    def get_by_id(self, provider_id: int, *, approved_only: bool = False) -> Provider | None: ...


class ProviderCalendar(Protocol):
    def list_for_provider(self, provider_id: int, start: date | None = None, end: date | None = None) -> list[ProviderAvailability]: ...
