"""Administrative HTTP routes."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

from app.core.errors import ApplicationError
from app.core.password_policy import validate_password_strength
from app.features.admin.service import AdminService
from app.features.providers.service import PLACEHOLDER_BIO, ProviderService
from app.features.verifications.service import VerificationService
from app.features.reviews.service import ReviewService
from app.features.admin.wiring import get_admin_service
from app.features.auth.dependencies import require_admin
from app.features.providers.wiring import get_provider_service
from app.features.reviews.wiring import get_review_service
from app.features.verifications.wiring import get_verification_service
from app.domain.models import ProviderCategory, ProviderStatus, User, UserRole
from app.features.providers.schemas import AdminProviderResponse
from app.features.verifications.schemas import VerificationResponse, VerificationReviewRequest
from app.features.reviews.schemas import ReviewResponse


router = APIRouter()


class AdminUserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: UserRole
    is_active: bool
    consent_at: datetime | None
    email_verified_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class AdminCreateUserRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    password_confirmation: str
    role: UserRole = UserRole.TOURIST
    consent_given: bool = True
    service_category: ProviderCategory | None = None

    _validate_password = field_validator('password')(validate_password_strength)


class AccountStatusRequest(BaseModel):
    is_active: bool


class RoleRequest(BaseModel):
    role: UserRole


class ProviderReviewRequest(BaseModel):
    status: ProviderStatus


class AdminOverviewResponse(BaseModel):
    users_by_role: dict[str, int]
    unverified_emails: int
    providers_by_status: dict[str, int]
    pending_verifications: int
    bookings_by_status: dict[str, int]
    reviews_total: int
    reviews_hidden: int
    vehicles_total: int
    vehicles_listed: int
    vehicles_hidden_by_admin: int
    rentals_by_status: dict[str, int]
    story_likes: int
    story_comments: int
    story_comments_removed: int


class AdminReviewResponse(BaseModel):
    id: int
    booking_id: int
    provider_id: int
    provider_name: str
    tourist_name: str
    rating: int
    comment: str | None
    is_hidden: bool
    created_at: datetime






def raise_application_error(error: ApplicationError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.get('/users', response_model=list[AdminUserResponse])
def list_users(
    _: User = Depends(require_admin),
    service: AdminService = Depends(get_admin_service),
) -> list[User]:
    return service.list_users()


@router.post('/users', response_model=AdminUserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminCreateUserRequest,
    current_admin: User = Depends(require_admin),
    service: AdminService = Depends(get_admin_service),
) -> User:
    try:
        return service.create_user(
            actor=current_admin,
            full_name=payload.full_name,
            email=payload.email,
            password=payload.password,
            password_confirmation=payload.password_confirmation,
            role=payload.role,
            consent_given=payload.consent_given,
            service_category=payload.service_category,
        )
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.patch('/users/{user_id}/status', response_model=AdminUserResponse)
def update_user_status(
    user_id: int,
    payload: AccountStatusRequest,
    current_admin: User = Depends(require_admin),
    service: AdminService = Depends(get_admin_service),
) -> User:
    try:
        return service.update_status(actor=current_admin, user_id=user_id, is_active=payload.is_active)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.patch('/users/{user_id}/role', response_model=AdminUserResponse)
def update_user_role(
    user_id: int,
    payload: RoleRequest,
    current_admin: User = Depends(require_admin),
    service: AdminService = Depends(get_admin_service),
) -> User:
    try:
        return service.update_role(actor=current_admin, user_id=user_id, role=payload.role)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.get('/overview', response_model=AdminOverviewResponse)
def get_overview(
    _: User = Depends(require_admin),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    return service.overview()


@router.get('/providers', response_model=list[AdminProviderResponse])
def list_providers(
    provider_status: ProviderStatus | None = Query(default=None, alias='status'),
    _: User = Depends(require_admin),
    service: ProviderService = Depends(get_provider_service),
    verification_service: VerificationService = Depends(get_verification_service),
) -> list[dict]:
    providers = service.list_for_admin(provider_status)
    ids = [provider.id for provider in providers]
    trust_levels = verification_service.trust_levels(ids)
    verifications = verification_service.list_for_providers(ids)
    return [
        {
            'id': provider.id,
            'user_id': provider.user_id,
            'full_name': provider.full_name,
            'email': provider.user.email,
            'email_verified': provider.user.email_verified_at is not None,
            'category': provider.category,
            'bio': provider.bio,
            'years_experience': provider.years_experience,
            'daily_rate': provider.daily_rate,
            'languages': provider.languages,
            'destinations': provider.destinations,
            'status': provider.status,
            'profile_complete': provider.bio != PLACEHOLDER_BIO,
            'trust_level': trust_levels[provider.id],
            'created_at': provider.created_at,
            'verifications': verifications.get(provider.id, []),
        }
        for provider in providers
    ]


@router.get('/reviews', response_model=list[AdminReviewResponse])
def list_reviews(
    _: User = Depends(require_admin),
    service: AdminService = Depends(get_admin_service),
) -> list[dict]:
    return [
        {
            'id': review.id,
            'booking_id': review.booking_id,
            'provider_id': review.provider_id,
            'provider_name': review.provider.full_name if review.provider else '',
            'tourist_name': review.tourist.full_name if review.tourist else '',
            'rating': review.rating,
            'comment': review.comment,
            'is_hidden': review.is_hidden,
            'created_at': review.created_at,
        }
        for review in service.list_reviews()
    ]


@router.patch('/reviews/{review_id}/show', response_model=ReviewResponse)
def show_review(
    review_id: int,
    _: User = Depends(require_admin),
    service: ReviewService = Depends(get_review_service),
):
    try:
        return service.hide(review_id=review_id, hidden=False)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.patch('/providers/{provider_id}/review')
def review_provider(
    provider_id: int,
    payload: ProviderReviewRequest,
    current_admin: User = Depends(require_admin),
    service: ProviderService = Depends(get_provider_service),
) -> dict[str, str]:
    try:
        provider = service.review(
            actor=current_admin,
            provider_id=provider_id,
            review_status=payload.status,
        )
    except ApplicationError as error:
        raise_application_error(error)
    return {'status': provider.status.value}


@router.get('/audit-logs')
def list_audit_logs(
    _: User = Depends(require_admin),
    service: AdminService = Depends(get_admin_service),
) -> list[dict[str, object]]:
    return service.list_audit_logs()


@router.patch('/providers/{provider_id}/verifications/{verification_id}/review', response_model=VerificationResponse)
def review_provider_verification(
    provider_id: int,
    verification_id: int,
    payload: VerificationReviewRequest,
    current_admin: User = Depends(require_admin),
    service: VerificationService = Depends(get_verification_service),
):
    try:
        record = service.review(
            actor=current_admin,
            provider_id=provider_id,
            verification_id=verification_id,
            status=payload.status,
            reason=payload.reason,
        )
        return record
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.patch('/reviews/{review_id}/hide', response_model=ReviewResponse)
def hide_review(
    review_id: int,
    _: User = Depends(require_admin),
    service: ReviewService = Depends(get_review_service),
):
    try:
        return service.hide(review_id=review_id)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')
