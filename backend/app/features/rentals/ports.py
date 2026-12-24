"""Ports of the rentals feature: vehicle and reservation storage, provider lookup and trust."""

from datetime import date
from typing import Protocol

from app.domain.models import Provider, Vehicle, VehicleKind, VehicleReservation


class Vehicles(Protocol):
    def get(self, vehicle_id: int) -> Vehicle | None: ...

    def list_public(self, *, destination_slug: str | None = None, kind: VehicleKind | None = None) -> list[Vehicle]: ...

    def list_for_provider(self, provider_id: int) -> list[Vehicle]: ...

    def list_all(self) -> list[Vehicle]: ...


class Reservations(Protocol):
    def get(self, reservation_id: int) -> VehicleReservation | None: ...

    def list_all(self) -> list[VehicleReservation]: ...

    def list_for_tourist(self, tourist_id: int) -> list[VehicleReservation]: ...

    def list_for_provider(self, provider_id: int) -> list[VehicleReservation]: ...

    def accepted_overlap(
        self,
        vehicle_id: int,
        first_day: date,
        last_day: date,
        *,
        exclude_reservation_id: int | None = None,
        lock_vehicle: bool = False,
    ) -> VehicleReservation | None: ...


class RentalProviders(Protocol):
    def get_by_user_id(self, user_id: int) -> Provider | None: ...


class TrustLevels(Protocol):
    """Trust labels come only from approved verification records."""

    def trust_levels(self, provider_ids: list[int]) -> dict[int, str]: ...


class KnownDestinations(Protocol):
    def get(self, slug: str) -> object | None: ...
