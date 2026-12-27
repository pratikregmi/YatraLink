"""Ports of the providers feature."""

from datetime import date, datetime
from decimal import Decimal
from typing import Protocol

from app.domain.models import Booking, Provider, ProviderAvailability, ProviderCategory, ProviderStatus


class Providers(Protocol):
    def get_by_id(self, provider_id: int, *, approved_only: bool = False) -> Provider | None: ...

    def get_by_user_id(self, user_id: int) -> Provider | None: ...

    def search(
        self,
        *,
        category: ProviderCategory | None = None,
        language: str | None = None,
        region: str | None = None,
        destination: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        free_from: date | None = None,
        free_until: date | None = None,
    ) -> list[Provider]: ...

    def accepted_bookings_between(self, provider_id: int, start: datetime, end: datetime) -> list[Booking]: ...

    def list_all(self, status: ProviderStatus | None = None) -> list[Provider]: ...

    def review_stats(self, provider_ids: list[int]) -> dict[int, tuple[int, float | None]]: ...

    def replace_service_areas(self, provider: Provider, destination_slugs: list[str]) -> None: ...


class Availability(Protocol):
    def list_for_provider(self, provider_id: int, start: date | None = None, end: date | None = None) -> list[ProviderAvailability]: ...

    def get_for_day(self, provider_id: int, day: date) -> ProviderAvailability | None: ...

    def add(self, availability: ProviderAvailability) -> ProviderAvailability: ...
