"""HTTP shapes for vehicle rentals. Rates are Nepalese rupees per day, set by each provider."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.domain.models import RentalStatus, Transmission, VehicleKind

KIND_LABELS = {
    VehicleKind.MOTORBIKE: 'Motorbike',
    VehicleKind.SCOOTER: 'Scooter',
    VehicleKind.CAR: 'Car',
    VehicleKind.JEEP: 'Jeep',
}


class VehicleWriteRequest(BaseModel):
    kind: VehicleKind
    title: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    seats: int = Field(ge=1, le=12)
    transmission: Transmission | None = None
    with_driver: bool = False
    daily_rate: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    destination_slug: str = Field(min_length=2, max_length=60)
    pickup_area: str = Field(min_length=2, max_length=160)
    is_active: bool = True

    @field_validator('title', 'pickup_area')
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip()


class PlaceRef(BaseModel):
    slug: str
    name: str


class OwnerRef(BaseModel):
    provider_id: int
    name: str


class VehicleResponse(BaseModel):
    id: int
    kind: VehicleKind
    kind_label: str
    title: str
    description: str | None
    seats: int
    transmission: Transmission | None
    with_driver: bool
    daily_rate: Decimal
    currency: str = 'NPR'
    destination: PlaceRef
    pickup_area: str
    owner: OwnerRef
    trust_level: str


class MyVehicleResponse(BaseModel):
    id: int
    kind: VehicleKind
    kind_label: str
    title: str
    description: str | None
    seats: int
    transmission: Transmission | None
    with_driver: bool
    daily_rate: Decimal
    currency: str = 'NPR'
    destination: PlaceRef
    pickup_area: str
    is_active: bool
    hidden_by_admin: bool = False


class ReservationCreateRequest(BaseModel):
    vehicle_id: int
    first_day: date
    last_day: date
    notes: str | None = Field(default=None, max_length=1000)


class ReservationStatusRequest(BaseModel):
    status: RentalStatus


class ReservationVehicleRef(BaseModel):
    id: int
    title: str
    kind: VehicleKind
    kind_label: str
    with_driver: bool
    destination: PlaceRef
    pickup_area: str


class ReservationResponse(BaseModel):
    id: int
    status: RentalStatus
    first_day: date
    last_day: date
    days: int
    price_snapshot: Decimal
    currency: str = 'NPR'
    notes: str | None
    vehicle: ReservationVehicleRef
    owner: OwnerRef
    tourist_name: str
    created_at: datetime | None


class AdminVehicleResponse(VehicleResponse):
    is_active: bool
    hidden_by_admin: bool
    owner_email: str
    owner_status: str
    created_at: datetime | None = None


class VehicleVisibilityRequest(BaseModel):
    hidden: bool
