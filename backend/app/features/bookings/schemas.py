from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.models import BookingStatus


class AvailabilityRequest(BaseModel):
    day: date
    is_blocked: bool
    note: str | None = Field(default=None, max_length=255)


class AvailabilityResponse(AvailabilityRequest):
    id: int
    provider_id: int

    model_config = ConfigDict(from_attributes=True)


class BookingCreateRequest(BaseModel):
    provider_id: int
    start_date: datetime
    end_date: datetime
    notes: str | None = Field(default=None, max_length=2000)


class BookingStatusRequest(BaseModel):
    status: BookingStatus


class BookingResponse(BaseModel):
    id: int
    tourist_id: int
    provider_id: int
    status: BookingStatus
    start_date: datetime
    end_date: datetime
    price_snapshot: Decimal
    notes: str | None
    provider_name: str = ''
    tourist_name: str = ''
    provider_category: str | None = None
    has_review: bool = False
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
