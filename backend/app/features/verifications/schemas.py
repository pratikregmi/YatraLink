from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.domain.models import VerificationStatus, VerificationType


class VerificationSubmitRequest(BaseModel):
    verification_type: VerificationType
    value: str = Field(min_length=1, max_length=500)


class VerificationReviewRequest(BaseModel):
    status: VerificationStatus
    reason: str | None = Field(default=None, max_length=1000)


class VerificationResponse(BaseModel):
    id: int
    provider_id: int
    verification_type: VerificationType
    value: str
    status: VerificationStatus
    review_reason: str | None
    reviewed_by_user_id: int | None
    reviewed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
