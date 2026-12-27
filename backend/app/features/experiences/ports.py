"""Ports of the experiences feature: listing and booking storage, provider lookup and trust."""

from datetime import date
from typing import Protocol

from app.domain.models import Experience, ExperienceBooking, ExperienceCategory, Provider


class Experiences(Protocol):
    def get(self, experience_id: int) -> Experience | None: ...

    def list_public(self, *, destination_slug: str | None = None, category: ExperienceCategory | None = None) -> list[Experience]: ...

    def list_for_provider(self, provider_id: int) -> list[Experience]: ...

    def list_all(self) -> list[Experience]: ...

    def list_waiting(self) -> list[Experience]: ...


class ExperienceBookings(Protocol):
    def get(self, booking_id: int) -> ExperienceBooking | None: ...

    def list_all(self) -> list[ExperienceBooking]: ...

    def list_for_tourist(self, tourist_id: int) -> list[ExperienceBooking]: ...

    def list_for_provider(self, provider_id: int) -> list[ExperienceBooking]: ...

    def accepted_people(
        self, experience_id: int, day: date, *, exclude_booking_id: int | None = None, lock_experience: bool = False,
    ) -> int: ...

    def open_request(self, experience_id: int, tourist_id: int, day: date) -> ExperienceBooking | None: ...


class ExperienceProviders(Protocol):
    def get_by_user_id(self, user_id: int) -> Provider | None: ...


class TrustLevels(Protocol):
    """Trust labels come only from approved verification records."""

    def trust_levels(self, provider_ids: list[int]) -> dict[int, str]: ...


class KnownDestinations(Protocol):
    def get(self, slug: str) -> object | None: ...
