from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.clock import to_utc_datetime

from app.domain.models import BookingStatus


class AvailabilityRequest(BaseModel):
    day: date
    is_blocked: bool
    note: str | None = Field(default=None, max_length=255)


class AvailabilityRangeRequest(BaseModel):
    first_day: date
    last_day: date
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

    # SQLite hands back naive datetimes (stored as UTC). Sent without a zone, browsers read
    # them as local time and show bookings a day early west of UTC, so always mark them UTC.
    @field_validator('start_date', 'end_date', 'created_at')
    @classmethod
    def _as_utc(cls, value: datetime | None) -> datetime | None:
        return to_utc_datetime(value)
