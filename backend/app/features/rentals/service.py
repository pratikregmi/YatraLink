"""Vehicle rentals: providers list bikes, scooters, cars and jeeps at their own daily rate;
travelers request dates; providers accept or decline. Framework-free: everything comes in
through ports.

Nothing here invents a listing: the public list only shows vehicles that an approved
provider added themselves.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.core.errors import ApplicationError
from app.core.ports import Notifier, UnitOfWork
from app.domain.models import (
    ProviderStatus,
    RentalStatus,
    Transmission,
    User,
    UserRole,
    Vehicle,
    VehicleKind,
    VehicleReservation,
)
from app.features.admin.ports import AuditLog
from app.features.rentals.ports import KnownDestinations, RentalProviders, Reservations, TrustLevels, Vehicles

MAX_RENTAL_DAYS = 60
# Same horizon as guide bookings.
MAX_DAYS_AHEAD = 730
MAX_DAILY_RATE = Decimal('1000000')
SEAT_LIMITS = {VehicleKind.MOTORBIKE: 2, VehicleKind.SCOOTER: 2, VehicleKind.CAR: 8, VehicleKind.JEEP: 12}

TRANSITIONS: dict[RentalStatus, set[RentalStatus]] = {
    RentalStatus.REQUESTED: {RentalStatus.ACCEPTED, RentalStatus.DECLINED, RentalStatus.CANCELLED},
    RentalStatus.ACCEPTED: {RentalStatus.CANCELLED, RentalStatus.COMPLETED},
    RentalStatus.DECLINED: set(),
    RentalStatus.CANCELLED: set(),
    RentalStatus.COMPLETED: set(),
}


@dataclass(frozen=True)
class VehicleDetails:
    kind: VehicleKind
    title: str
    description: str | None
    seats: int
    transmission: Transmission | None
    with_driver: bool
    daily_rate: Decimal
    destination_slug: str
    pickup_area: str


@dataclass(frozen=True)
class PublicVehicle:
    vehicle: Vehicle
    trust_level: str


def is_public(vehicle: Vehicle) -> bool:
    provider = vehicle.provider
    return (
        vehicle.is_active
        and not vehicle.hidden_by_admin
        and provider is not None
        and provider.status == ProviderStatus.APPROVED
        and provider.user is not None
        and provider.user.is_active
    )


class RentalService:
    def __init__(
        self,
        *,
        uow: UnitOfWork,
        vehicles: Vehicles,
        reservations: Reservations,
        providers: RentalProviders,
        trust: TrustLevels,
        destinations: KnownDestinations,
        notifier: Notifier,
        audit: AuditLog,
        today=date.today,
    ):
        self.uow = uow
        self.vehicles = vehicles
        self.reservations = reservations
        self.providers = providers
        self.trust = trust
        self.destinations = destinations
        self.notifier = notifier
        self.audit = audit
        self.today = today

    # ---------- public ----------

    def public_vehicles(self, *, destination: str | None = None, kind: VehicleKind | None = None) -> list[PublicVehicle]:
        vehicles = [item for item in self.vehicles.list_public(destination_slug=destination, kind=kind) if is_public(item)]
        levels = self.trust.trust_levels(sorted({item.provider_id for item in vehicles}))
        return [PublicVehicle(item, levels.get(item.provider_id, 'unverified')) for item in vehicles]

    def public_vehicle(self, vehicle_id: int) -> PublicVehicle:
        vehicle = self.vehicles.get(vehicle_id)
        if vehicle is None or not is_public(vehicle):
            raise ApplicationError('Vehicle not found', 404)
        level = self.trust.trust_levels([vehicle.provider_id]).get(vehicle.provider_id, 'unverified')
        return PublicVehicle(vehicle, level)

    # ---------- provider: vehicles ----------

    def _provider_for(self, user: User):
        provider = self.providers.get_by_user_id(user.id) if user.role in {UserRole.LOCAL_GUIDE, UserRole.PROVIDER} else None
        if provider is None:
            raise ApplicationError('Only guide and provider accounts can list vehicles', 403)
        return provider

    def _validate(self, details: VehicleDetails) -> None:
        if not details.title.strip():
            raise ApplicationError('Give the vehicle a name, such as its make and model', 400)
        if not details.pickup_area.strip():
            raise ApplicationError('Say where travelers pick the vehicle up', 400)
        if self.destinations.get(details.destination_slug) is None:
            raise ApplicationError('Unknown destination', 400)
        limit = SEAT_LIMITS[details.kind]
        if not 1 <= details.seats <= limit:
            raise ApplicationError(f'A {details.kind.value} can have 1 to {limit} seats', 400)
        if details.with_driver and details.kind in {VehicleKind.MOTORBIKE, VehicleKind.SCOOTER}:
            raise ApplicationError('Bikes and scooters are rented without a driver', 400)
        if not Decimal('0') < details.daily_rate <= MAX_DAILY_RATE:
            raise ApplicationError('Set a daily rate above zero', 400)

    def _apply(self, vehicle: Vehicle, details: VehicleDetails) -> None:
        vehicle.kind = details.kind
        vehicle.title = details.title.strip()
        vehicle.description = details.description.strip() if details.description and details.description.strip() else None
        vehicle.seats = details.seats
        vehicle.transmission = details.transmission
        vehicle.with_driver = details.with_driver
        vehicle.daily_rate = details.daily_rate
        vehicle.destination_slug = details.destination_slug
        vehicle.pickup_area = details.pickup_area.strip()

    def my_vehicles(self, user: User) -> list[Vehicle]:
        return self.vehicles.list_for_provider(self._provider_for(user).id)

    def add_vehicle(self, user: User, details: VehicleDetails) -> Vehicle:
        provider = self._provider_for(user)
        self._validate(details)
        vehicle = Vehicle(provider_id=provider.id, is_active=True)
        self._apply(vehicle, details)
        self.uow.add(vehicle)
        self.uow.commit()
        self.uow.refresh(vehicle)
        return vehicle

    def _own_vehicle(self, user: User, vehicle_id: int) -> Vehicle:
        provider = self._provider_for(user)
        vehicle = self.vehicles.get(vehicle_id)
        if vehicle is None or vehicle.provider_id != provider.id:
            raise ApplicationError('Vehicle not found', 404)
        return vehicle

    def update_vehicle(self, user: User, vehicle_id: int, details: VehicleDetails, *, is_active: bool) -> Vehicle:
        vehicle = self._own_vehicle(user, vehicle_id)
        self._validate(details)
        self._apply(vehicle, details)
        vehicle.is_active = is_active
        self.uow.commit()
        self.uow.refresh(vehicle)
        return vehicle

    # ---------- admin ----------

    def admin_vehicles(self) -> list[PublicVehicle]:
        vehicles = self.vehicles.list_all()
        levels = self.trust.trust_levels(sorted({item.provider_id for item in vehicles}))
        return [PublicVehicle(item, levels.get(item.provider_id, 'unverified')) for item in vehicles]

    def set_hidden_by_admin(self, *, actor: User, vehicle_id: int, hidden: bool) -> PublicVehicle:
        if actor.role != UserRole.ADMIN:
            raise ApplicationError('Administrator access required', 403)
        vehicle = self.vehicles.get(vehicle_id)
        if vehicle is None:
            raise ApplicationError('Vehicle not found', 404)
        if vehicle.hidden_by_admin != hidden:
            vehicle.hidden_by_admin = hidden
            self.audit.add(
                actor.id,
                'vehicle.hidden' if hidden else 'vehicle.shown',
                vehicle.provider.user_id,
                {'vehicle_id': vehicle.id, 'title': vehicle.title},
            )
            self.uow.commit()
        vehicle = self.vehicles.get(vehicle_id)
        level = self.trust.trust_levels([vehicle.provider_id]).get(vehicle.provider_id, 'unverified')
        return PublicVehicle(vehicle, level)

    # ---------- reservations ----------

    def reserve(self, *, tourist: User, vehicle_id: int, first_day: date, last_day: date, notes: str | None) -> VehicleReservation:
        if tourist.role != UserRole.TOURIST:
            raise ApplicationError('Only traveler accounts can reserve vehicles', 403)
        vehicle = self.public_vehicle(vehicle_id).vehicle
        if vehicle.provider.user_id == tourist.id:
            raise ApplicationError('You cannot reserve your own vehicle', 400)
        # One day of slack, as for guide bookings: it can still be yesterday for a traveler west of the server.
        if first_day < self.today() - timedelta(days=1):
            raise ApplicationError('Pick a start day from today onwards', 400)
        if first_day > self.today() + timedelta(days=MAX_DAYS_AHEAD):
            raise ApplicationError('Pick dates within the next two years', 400)
        if last_day < first_day:
            raise ApplicationError('The last day must be on or after the first day', 400)
        days = (last_day - first_day).days + 1
        if days > MAX_RENTAL_DAYS:
            raise ApplicationError(f'Reservations can be at most {MAX_RENTAL_DAYS} days', 400)
        if self.reservations.accepted_overlap(vehicle.id, first_day, last_day) is not None:
            raise ApplicationError('This vehicle is already reserved for some of those days', 409)
        reservation = VehicleReservation(
            vehicle_id=vehicle.id,
            tourist_id=tourist.id,
            status=RentalStatus.REQUESTED,
            first_day=first_day,
            last_day=last_day,
            price_snapshot=Decimal(vehicle.daily_rate) * days,
            notes=notes.strip() if notes and notes.strip() else None,
        )
        self.uow.add(reservation)
        self.uow.commit()
        self.uow.refresh(reservation)
        self.notifier.rental_requested(reservation)
        return reservation

    def reservations_for(self, user: User) -> list[VehicleReservation]:
        if user.role == UserRole.ADMIN:
            return self.reservations.list_all()
        if user.role == UserRole.TOURIST:
            return self.reservations.list_for_tourist(user.id)
        provider = self.providers.get_by_user_id(user.id)
        return self.reservations.list_for_provider(provider.id) if provider is not None else []

    def change_status(self, *, actor: User, reservation_id: int, status: RentalStatus) -> VehicleReservation:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise ApplicationError('Reservation not found', 404)
        is_owner = reservation.vehicle.provider.user_id == actor.id
        is_tourist = reservation.tourist_id == actor.id
        is_admin = actor.role == UserRole.ADMIN
        if not (is_owner or is_tourist or is_admin):
            raise ApplicationError('Reservation not found', 404)
        if status not in TRANSITIONS[reservation.status]:
            raise ApplicationError('This reservation can no longer change that way', 409)
        if status in {RentalStatus.ACCEPTED, RentalStatus.DECLINED, RentalStatus.COMPLETED} and not (is_owner or is_admin):
            raise ApplicationError('Only the vehicle owner can do this', 403)
        if status == RentalStatus.COMPLETED and self.today() <= reservation.last_day:
            raise ApplicationError('A rental can be completed after its last day', 409)
        if status == RentalStatus.ACCEPTED:
            overlap = self.reservations.accepted_overlap(
                reservation.vehicle_id,
                reservation.first_day,
                reservation.last_day,
                exclude_reservation_id=reservation.id,
                lock_vehicle=True,
            )
            if overlap is not None:
                raise ApplicationError('You already accepted a reservation for some of those days', 409)
        reservation.status = status
        if is_admin and not (is_owner or is_tourist):
            self.audit.add(
                actor.id,
                'rental.status_changed',
                reservation.tourist_id,
                {'reservation_id': reservation.id, 'status': status.value},
            )
        self.uow.commit()
        self.uow.refresh(reservation)
        self.notifier.rental_status_changed(reservation, changed_by_owner=is_owner)
        return reservation
