"""HTTP adapter for vehicle rentals (mounted at /rentals)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.errors import ApplicationError
from app.domain.models import User, Vehicle, VehicleKind, VehicleReservation
from app.features.auth.dependencies import get_current_user, require_admin
from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.rentals.schemas import (
    AdminVehicleResponse,
    VehicleVisibilityRequest,
    KIND_LABELS,
    MyVehicleResponse,
    OwnerRef,
    PlaceRef,
    ReservationCreateRequest,
    ReservationResponse,
    ReservationStatusRequest,
    ReservationVehicleRef,
    VehicleResponse,
    VehicleWriteRequest,
)
from app.features.rentals.service import PublicVehicle, RentalService, VehicleDetails
from app.features.rentals.wiring import get_rental_service

router = APIRouter()
admin_router = APIRouter()
_destinations = StaticDestinationCatalog()


def _fail(error: ApplicationError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.detail)


def _place(slug: str) -> PlaceRef:
    destination = _destinations.get(slug)
    return PlaceRef(slug=slug, name=destination.name if destination else slug)


def _owner(vehicle: Vehicle) -> OwnerRef:
    return OwnerRef(provider_id=vehicle.provider_id, name=vehicle.provider.user.full_name)


def _public(item: PublicVehicle) -> VehicleResponse:
    vehicle = item.vehicle
    return VehicleResponse(
        id=vehicle.id,
        kind=vehicle.kind,
        kind_label=KIND_LABELS[vehicle.kind],
        title=vehicle.title,
        description=vehicle.description,
        seats=vehicle.seats,
        transmission=vehicle.transmission,
        with_driver=vehicle.with_driver,
        daily_rate=vehicle.daily_rate,
        destination=_place(vehicle.destination_slug),
        pickup_area=vehicle.pickup_area,
        owner=_owner(vehicle),
        trust_level=item.trust_level,
    )


def _mine(vehicle: Vehicle) -> MyVehicleResponse:
    return MyVehicleResponse(
        id=vehicle.id,
        kind=vehicle.kind,
        kind_label=KIND_LABELS[vehicle.kind],
        title=vehicle.title,
        description=vehicle.description,
        seats=vehicle.seats,
        transmission=vehicle.transmission,
        with_driver=vehicle.with_driver,
        daily_rate=vehicle.daily_rate,
        destination=_place(vehicle.destination_slug),
        pickup_area=vehicle.pickup_area,
        is_active=vehicle.is_active,
        hidden_by_admin=vehicle.hidden_by_admin,
    )


def _reservation(item: VehicleReservation) -> ReservationResponse:
    vehicle = item.vehicle
    return ReservationResponse(
        id=item.id,
        status=item.status,
        first_day=item.first_day,
        last_day=item.last_day,
        days=item.days,
        price_snapshot=item.price_snapshot,
        notes=item.notes,
        vehicle=ReservationVehicleRef(
            id=vehicle.id,
            title=vehicle.title,
            kind=vehicle.kind,
            kind_label=KIND_LABELS[vehicle.kind],
            with_driver=vehicle.with_driver,
            destination=_place(vehicle.destination_slug),
            pickup_area=vehicle.pickup_area,
        ),
        owner=_owner(vehicle),
        tourist_name=item.tourist.full_name,
        created_at=item.created_at,
    )


def _details(payload: VehicleWriteRequest) -> VehicleDetails:
    return VehicleDetails(
        kind=payload.kind,
        title=payload.title,
        description=payload.description,
        seats=payload.seats,
        transmission=payload.transmission,
        with_driver=payload.with_driver,
        daily_rate=payload.daily_rate,
        destination_slug=payload.destination_slug,
        pickup_area=payload.pickup_area,
    )


# ---------- public ----------


@router.get('/vehicles', response_model=list[VehicleResponse])
def list_vehicles(
    destination: str | None = Query(default=None, max_length=60),
    kind: VehicleKind | None = None,
    service: RentalService = Depends(get_rental_service),
) -> list[VehicleResponse]:
    return [_public(item) for item in service.public_vehicles(destination=destination, kind=kind)]


@router.get('/vehicles/{vehicle_id}', response_model=VehicleResponse)
def get_vehicle(vehicle_id: int, service: RentalService = Depends(get_rental_service)) -> VehicleResponse:
    try:
        return _public(service.public_vehicle(vehicle_id))
    except ApplicationError as error:
        raise _fail(error) from error


# ---------- provider: own vehicles ----------


@router.get('/my-vehicles', response_model=list[MyVehicleResponse])
def my_vehicles(user: User = Depends(get_current_user), service: RentalService = Depends(get_rental_service)) -> list[MyVehicleResponse]:
    try:
        return [_mine(vehicle) for vehicle in service.my_vehicles(user)]
    except ApplicationError as error:
        raise _fail(error) from error


@router.post('/my-vehicles', response_model=MyVehicleResponse, status_code=status.HTTP_201_CREATED)
def add_vehicle(
    payload: VehicleWriteRequest,
    user: User = Depends(get_current_user),
    service: RentalService = Depends(get_rental_service),
) -> MyVehicleResponse:
    try:
        return _mine(service.add_vehicle(user, _details(payload)))
    except ApplicationError as error:
        raise _fail(error) from error


@router.put('/my-vehicles/{vehicle_id}', response_model=MyVehicleResponse)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleWriteRequest,
    user: User = Depends(get_current_user),
    service: RentalService = Depends(get_rental_service),
) -> MyVehicleResponse:
    try:
        return _mine(service.update_vehicle(user, vehicle_id, _details(payload), is_active=payload.is_active))
    except ApplicationError as error:
        raise _fail(error) from error


# ---------- reservations ----------


@router.post('/reservations', response_model=ReservationResponse, status_code=status.HTTP_201_CREATED)
def reserve(
    payload: ReservationCreateRequest,
    user: User = Depends(get_current_user),
    service: RentalService = Depends(get_rental_service),
) -> ReservationResponse:
    try:
        reservation = service.reserve(
            tourist=user,
            vehicle_id=payload.vehicle_id,
            first_day=payload.first_day,
            last_day=payload.last_day,
            notes=payload.notes,
        )
    except ApplicationError as error:
        raise _fail(error) from error
    return _reservation(reservation)


@router.get('/reservations', response_model=list[ReservationResponse])
def my_reservations(
    user: User = Depends(get_current_user),
    service: RentalService = Depends(get_rental_service),
) -> list[ReservationResponse]:
    return [_reservation(item) for item in service.reservations_for(user)]


@router.patch('/reservations/{reservation_id}/status', response_model=ReservationResponse)
def change_reservation_status(
    reservation_id: int,
    payload: ReservationStatusRequest,
    user: User = Depends(get_current_user),
    service: RentalService = Depends(get_rental_service),
) -> ReservationResponse:
    try:
        return _reservation(service.change_status(actor=user, reservation_id=reservation_id, status=payload.status))
    except ApplicationError as error:
        raise _fail(error) from error


# ---------- admin (mounted at /admin/rentals) ----------


def _admin(item: PublicVehicle) -> AdminVehicleResponse:
    vehicle = item.vehicle
    return AdminVehicleResponse(
        **_public(item).model_dump(),
        is_active=vehicle.is_active,
        hidden_by_admin=vehicle.hidden_by_admin,
        owner_email=vehicle.provider.user.email,
        owner_status=vehicle.provider.status.value,
        created_at=vehicle.created_at,
    )


@admin_router.get('/vehicles', response_model=list[AdminVehicleResponse])
def admin_vehicles(
    _: User = Depends(require_admin),
    service: RentalService = Depends(get_rental_service),
) -> list[AdminVehicleResponse]:
    return [_admin(item) for item in service.admin_vehicles()]


@admin_router.patch('/vehicles/{vehicle_id}/visibility', response_model=AdminVehicleResponse)
def admin_vehicle_visibility(
    vehicle_id: int,
    payload: VehicleVisibilityRequest,
    current_admin: User = Depends(require_admin),
    service: RentalService = Depends(get_rental_service),
) -> AdminVehicleResponse:
    try:
        return _admin(service.set_hidden_by_admin(actor=current_admin, vehicle_id=vehicle_id, hidden=payload.hidden))
    except ApplicationError as error:
        raise _fail(error) from error
