from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

ItemKind = Literal['destination', 'stay', 'guide', 'vehicle', 'culture', 'food', 'note']


class PlanCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    start_date: date | None = None
    day_count: int = Field(default=3, ge=1, le=30)


class PlanUpdateRequest(BaseModel):
    """Only the fields sent are changed; send start_date as null to clear it."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    start_date: date | None = None
    day_count: int | None = Field(default=None, ge=1, le=30)
    notes: str | None = Field(default=None, max_length=2400)


class ItemCreateRequest(BaseModel):
    kind: ItemKind
    ref: str = Field(default='', max_length=80)
    day: int | None = Field(default=None, ge=1, le=30)
    note: str | None = Field(default=None, max_length=600)


class ItemUpdateRequest(BaseModel):
    """Send day as null to move an item back to ideas."""

    day: int | None = Field(default=None, ge=1, le=30)
    note: str | None = Field(default=None, max_length=600)


class ItemMoveRequest(BaseModel):
    direction: Literal['up', 'down']


class TargetResponse(BaseModel):
    title: str
    subtitle: str
    destination_slug: str
    photo: str


class ItemResponse(BaseModel):
    id: int
    day: int | None
    kind: ItemKind
    ref: str
    note: str
    available: bool
    target: TargetResponse | None


class PlanResponse(BaseModel):
    id: int
    title: str
    start_date: date | None
    day_count: int
    notes: str
    updated_at: datetime
    items: list[ItemResponse]
    # Only the owner sees this. None while sharing is off.
    share_token: str | None = None


class CopiedPlanResponse(BaseModel):
    plan: PlanResponse
    skipped: int


class SharedItemResponse(BaseModel):
    day: int | None
    kind: ItemKind
    ref: str
    note: str
    available: bool
    target: TargetResponse | None


class SharedPlanResponse(BaseModel):
    """What a share link shows: the plan itself. Never bookings, messages, ids or account details."""

    title: str
    start_date: date | None
    day_count: int
    notes: str
    owner_first_name: str
    updated_at: datetime
    items: list[SharedItemResponse]


class PlanSummaryResponse(BaseModel):
    id: int
    title: str
    start_date: date | None
    day_count: int
    item_count: int
    places: list[str]
    updated_at: datetime
