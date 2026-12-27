"""HTTP shapes for local experiences. Prices are Nepalese rupees per person, set by each guide."""

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.domain.models import ExperienceBookingStatus, ExperienceCategory, ExperienceStatus

CATEGORY_LABELS = {
    ExperienceCategory.COOKING: 'Cooking and food',
    ExperienceCategory.CRAFT: 'Craft workshop',
    ExperienceCategory.WALK: 'Walk and heritage',
    ExperienceCategory.NATURE: 'Nature',
    ExperienceCategory.SPIRITUAL: 'Spiritual and wellbeing',
    ExperienceCategory.ADVENTURE: 'Adventure',
    ExperienceCategory.OTHER: 'Other',
}

TIME_PATTERN = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')


class ExperienceWriteRequest(BaseModel):
    category: ExperienceCategory
    title: str = Field(min_length=5, max_length=120)
    summary: str = Field(min_length=20, max_length=300)
    description: str = Field(min_length=80, max_length=5000)
    destination_slug: str = Field(min_length=2, max_length=60)
    meeting_point: str = Field(min_length=2, max_length=160)
    duration_minutes: int = Field(ge=30, le=720)
    price_per_person: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    max_group: int = Field(ge=1, le=30)
    weekdays: list[int] = Field(min_length=1, max_length=7)
    start_time: str | None = Field(default=None, max_length=5)
    includes: str | None = Field(default=None, max_length=1000)

    @field_validator('title', 'summary', 'description', 'meeting_point')
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip()

    @field_validator('weekdays')
    @classmethod
    def _weekdays(cls, value: list[int]) -> list[int]:
        if any(day < 0 or day > 6 for day in value):
            raise ValueError('Weekdays go from 0 (Monday) to 6 (Sunday)')
        return sorted(set(value))

    @field_validator('start_time')
    @classmethod
    def _time(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        if not TIME_PATTERN.match(value.strip()):
            raise ValueError('Use a 24-hour time such as 09:30')
        return value.strip()


class ActiveRequest(BaseModel):
    is_active: bool


class PlaceRef(BaseModel):
    slug: str
    name: str


class GuideRef(BaseModel):
    provider_id: int
    name: str
    languages: list[str]


class ExperienceResponse(BaseModel):
    id: int
    category: ExperienceCategory
    category_label: str
    title: str
    summary: str
    description: str
    destination: PlaceRef
    meeting_point: str
    duration_minutes: int
    price_per_person: Decimal
    currency: str = 'NPR'
    max_group: int
    weekdays: list[int]
    start_time: str | None
    includes: str | None
    guide: GuideRef
    trust_level: str


class MyExperienceResponse(ExperienceResponse):
    status: ExperienceStatus
    review_note: str | None
    submitted_at: datetime | None
    reviewed_at: datetime | None
    is_active: bool
    hidden_by_admin: bool
    is_public: bool


class AdminExperienceResponse(MyExperienceResponse):
    guide_email: str
    guide_status: str
    created_at: datetime | None


class ReviewRequest(BaseModel):
    decision: Literal['approve', 'reject']
    note: str | None = Field(default=None, max_length=500)


class VisibilityRequest(BaseModel):
    hidden: bool


class PlacesResponse(BaseModel):
    day: date
    runs: bool
    places_left: int


class BookingCreateRequest(BaseModel):
    experience_id: int
    day: date
    people: int = Field(ge=1, le=30)
    notes: str | None = Field(default=None, max_length=1000)


class BookingStatusRequest(BaseModel):
    status: ExperienceBookingStatus


class BookingExperienceRef(BaseModel):
    id: int
    title: str
    category_label: str
    destination: PlaceRef
    meeting_point: str
    start_time: str | None
    duration_minutes: int


class BookingResponse(BaseModel):
    id: int
    status: ExperienceBookingStatus
    day: date
    people: int
    price_snapshot: Decimal
    currency: str = 'NPR'
    notes: str | None
    experience: BookingExperienceRef
    guide: GuideRef
    tourist_name: str
    created_at: datetime | None
