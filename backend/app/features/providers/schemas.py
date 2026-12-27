from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.features.explore.catalog import DESTINATIONS_BY_SLUG, SUPPORTED_LANGUAGE_KEYS
from app.domain.models import ProviderCategory, ProviderStatus
from app.features.verifications.schemas import VerificationResponse


def display_languages(value: str | list[str] | None) -> list[str]:
    """Stored lower-case and comma-separated; returned with the catalog's display names."""
    items = value.split(',') if isinstance(value, str) else (value or [])
    names = [part.strip() for part in items if part and part.strip()]
    return [SUPPORTED_LANGUAGE_KEYS.get(name.lower(), name.title()) for name in names]


def _clean_languages(value: list[str]) -> list[str]:
    cleaned: list[str] = []
    for item in value:
        key = item.strip().lower()
        if not key:
            continue
        if key not in SUPPORTED_LANGUAGE_KEYS:
            raise ValueError(f'Unsupported language: {item.strip()}')
        if key not in cleaned:
            cleaned.append(key)
    return cleaned


def _clean_destinations(value: list[str]) -> list[str]:
    cleaned: list[str] = []
    for item in value:
        slug = item.strip().lower()
        if slug not in DESTINATIONS_BY_SLUG:
            raise ValueError(f'Unknown destination: {item.strip()}')
        if slug not in cleaned:
            cleaned.append(slug)
    return cleaned


class ProviderOnboardRequest(BaseModel):
    category: ProviderCategory
    bio: str = Field(min_length=20, max_length=2000)
    years_experience: int = Field(ge=0, le=80)
    daily_rate: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    languages: list[str] = Field(default_factory=list, max_length=20)
    region: str | None = Field(default=None, max_length=120)
    destinations: list[str] = Field(default_factory=list, max_length=20)

    _validate_languages = field_validator('languages')(lambda value: _clean_languages(value))
    _validate_destinations = field_validator('destinations')(lambda value: _clean_destinations(value))


class ProviderUpdateRequest(BaseModel):
    """Partial edit of an onboarded profile; omitted fields stay as they are."""

    category: ProviderCategory | None = None
    bio: str | None = Field(default=None, min_length=20, max_length=2000)
    years_experience: int | None = Field(default=None, ge=0, le=80)
    daily_rate: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    languages: list[str] | None = Field(default=None, min_length=1, max_length=20)
    destinations: list[str] | None = Field(default=None, min_length=1, max_length=20)

    _validate_languages = field_validator('languages')(lambda value: None if value is None else _clean_languages(value))
    _validate_destinations = field_validator('destinations')(
        lambda value: None if value is None else _clean_destinations(value),
    )


class AdminProviderResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: str
    email_verified: bool
    category: ProviderCategory
    bio: str
    years_experience: int
    daily_rate: Decimal | None
    languages: list[str]
    destinations: list[str]
    status: ProviderStatus
    profile_complete: bool
    trust_level: str
    created_at: datetime | None
    verifications: list[VerificationResponse]

    _split_languages = field_validator('languages', mode='before')(lambda value: display_languages(value))


class ProviderServiceAreasRequest(BaseModel):
    destinations: list[str] = Field(min_length=1, max_length=20)

    _validate_destinations = field_validator('destinations')(lambda value: _clean_destinations(value))


class ProviderResponse(BaseModel):
    id: int
    user_id: int
    full_name: str = ''
    category: ProviderCategory
    bio: str
    years_experience: int
    daily_rate: Decimal | None
    languages: list[str]
    region: str | None
    destinations: list[str] = Field(default_factory=list)
    status: ProviderStatus
    trust_level: str = 'unverified'

    model_config = ConfigDict(from_attributes=True)

    _split_languages = field_validator('languages', mode='before')(lambda value: display_languages(value))


class ProviderDiscoveryResponse(ProviderResponse):
    review_count: int = 0
    average_rating: float | None = None


class BusyDaysResponse(BaseModel):
    start: date
    end: date
    # Days the guide can't take a new booking. Dates only: never who booked or why.
    days: list[date]
