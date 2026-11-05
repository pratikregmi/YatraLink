from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import ProviderCategory, ProviderStatus


class ProviderOnboardRequest(BaseModel):
    category: ProviderCategory
    bio: str = Field(min_length=20, max_length=2000)
    years_experience: int = Field(ge=0, le=80)
    daily_rate: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    languages: list[str] = Field(default_factory=list, max_length=20)
    region: str | None = Field(default=None, max_length=120)


class ProviderResponse(BaseModel):
    id: int
    user_id: int
    category: ProviderCategory
    bio: str
    years_experience: int
    daily_rate: Decimal | None
    languages: list[str]
    region: str | None
    status: ProviderStatus
    trust_level: str = 'unverified'

    model_config = ConfigDict(from_attributes=True)

    @field_validator('languages', mode='before')
    @classmethod
    def split_languages(cls, value: str | list[str] | None) -> list[str]:
        if isinstance(value, str):
            return [item for item in (part.strip() for part in value.split(',')) if item]
        return value or []


class ProviderDiscoveryResponse(ProviderResponse):
    pass
