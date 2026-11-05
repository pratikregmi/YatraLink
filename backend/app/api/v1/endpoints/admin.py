"""Administrative HTTP routes."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr

from app.application.exceptions import ApplicationError
from app.application.services.admin_service import AdminService
from app.application.services.provider_service import ProviderService
from app.application.services.verification_service import VerificationService
from app.application.services.review_service import ReviewService
from app.api.v1.endpoints.auth import get_db, require_admin
from app.models import ProviderCategory, ProviderStatus, User, UserRole
from app.schemas.verifications import VerificationResponse, VerificationReviewRequest
from app.schemas.reviews import ReviewResponse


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


class AccountStatusRequest(BaseModel):
    is_active: bool


class RoleRequest(BaseModel):
    role: UserRole


class ProviderReviewRequest(BaseModel):
    status: ProviderStatus


def get_admin_service(db=Depends(get_db)) -> AdminService:
    return AdminService(db)


def get_provider_service(db=Depends(get_db)) -> ProviderService:
    return ProviderService(db)


def get_verification_service(db=Depends(get_db)) -> VerificationService:
    return VerificationService(db)


def get_review_service(db=Depends(get_db)) -> ReviewService:
    return ReviewService(db)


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
