"""Authentication HTTP routes and FastAPI security dependencies."""

from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy.orm import Session

from app.application.exceptions import ApplicationError
from app.application.password_policy import validate_password_strength
from app.application.services.auth_service import (
    AuthService,
    create_access_token,
)
from app.config import get_settings
from app.database import SessionLocal
from app.infrastructure.repositories.user_repository import UserRepository
from app.infrastructure.security.csrf import (
    CSRF_COOKIE_NAME,
    require_csrf_for_cookie_auth,
    set_refresh_cookie,
)
from app.infrastructure.security.password_hasher import hash_password
from app.infrastructure.security.jwt_service import decode_access_token
from app.models import ProviderCategory, User, UserRole


settings = get_settings()
security = HTTPBearer(auto_error=False)
router = APIRouter()

__all__ = [
    'SignupRequest',
    'LoginRequest',
    'TokenResponse',
    'UserResponse',
    'get_db',
    'hash_password',
    'create_access_token',
    'get_current_user',
    'require_role',
    'require_admin',
    'create_user_for_role',
]


class SignupRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    password_confirmation: str
    consent_given: bool = False
    service_category: ProviderCategory | None = None

    @field_validator('full_name')
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError('Full name is required')
        return cleaned

    _validate_password = field_validator('password')(validate_password_strength)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class EmailVerificationRequest(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class EmailVerificationResult(BaseModel):
    detail: str
    email: str
    role: str
    full_name: str


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
    token: str
    password: str
    password_confirmation: str

    _validate_password = field_validator('password')(validate_password_strength)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    consent_at: object | None = None
    email_verified_at: object | None = None

    model_config = ConfigDict(from_attributes=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


def _raise_application_error(error: ApplicationError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Not authenticated')

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = payload.get('sub')
        if payload.get('type') != 'access':
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token type')
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token')
        user_id = int(user_id)
    except HTTPException:
        raise
    except (jwt.PyJWTError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid or expired token') from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Account is inactive')
    if settings.email_verification_required and user.email_verified_at is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Email verification required')
    return user


def require_role(role: UserRole):
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role != role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Not authorized')
        return current_user

    return dependency


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Administrator access required')
    return current_user


def create_user_for_role(
    payload: SignupRequest,
    db: Session,
    role: UserRole,
    created_by_user_id: int | None = None,
) -> User:
    try:
        user = AuthService(db).create_user(
            full_name=payload.full_name,
            email=payload.email,
            password=payload.password,
            password_confirmation=payload.password_confirmation,
            consent_given=payload.consent_given,
            role=role,
            service_category=payload.service_category,
            created_by_user_id=created_by_user_id,
        )
        if settings.email_verification_required:
            AuthService(db).issue_email_verification(user)
        return user
    except ApplicationError as error:
        _raise_application_error(error)
    raise AssertionError('unreachable')


@router.post('/tourist/signup', response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup_tourist(payload: SignupRequest, db: Session = Depends(get_db)) -> User:
    return create_user_for_role(payload=payload, db=db, role=UserRole.TOURIST)


@router.post('/guide/signup', response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup_guide(payload: SignupRequest, db: Session = Depends(get_db)) -> User:
    return create_user_for_role(payload=payload, db=db, role=UserRole.LOCAL_GUIDE)


@router.post('/blogger/signup', response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup_blogger(payload: SignupRequest, db: Session = Depends(get_db)) -> User:
    return create_user_for_role(payload=payload, db=db, role=UserRole.BLOGGER)


def login_user_by_role(
    payload: LoginRequest,
    db: Session,
    role: UserRole | None = None,
    response: Response | None = None,
) -> dict[str, str]:
    try:
        tokens = AuthService(db).login(payload.email, payload.password, role)
    except ApplicationError as error:
        _raise_application_error(error)
    if response is not None:
        set_refresh_cookie(response, tokens.refresh_token)
    return {'access_token': tokens.access_token, 'token_type': 'bearer'}


@router.post('/tourist/login', response_model=TokenResponse)
def login_tourist(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    return login_user_by_role(payload=payload, db=db, role=UserRole.TOURIST, response=response)


@router.post('/guide/login', response_model=TokenResponse)
def login_guide(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    return login_user_by_role(payload=payload, db=db, role=UserRole.LOCAL_GUIDE, response=response)


@router.post('/blogger/login', response_model=TokenResponse)
def login_blogger(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    return login_user_by_role(payload=payload, db=db, role=UserRole.BLOGGER, response=response)


@router.post('/admin/login', response_model=TokenResponse)
def login_admin(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    return login_user_by_role(payload=payload, db=db, role=UserRole.ADMIN, response=response)


@router.post('/refresh', response_model=TokenResponse)
def refresh_access_token(
    request: Request,
    response: Response,
    refresh_token: str | None = None,
    csrf_header: str | None = Header(default=None, alias='X-CSRF-Token'),
    service: AuthService = Depends(get_auth_service),
) -> dict[str, str]:
    require_csrf_for_cookie_auth(request, csrf_header, refresh_token)
    token_value = refresh_token or request.cookies.get('refresh_token')
    if token_value is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Refresh token missing')
    try:
        tokens = service.refresh(token_value)
    except ApplicationError as error:
        _raise_application_error(error)
    set_refresh_cookie(response, tokens.refresh_token)
    return {'access_token': tokens.access_token, 'token_type': 'bearer'}


@router.post('/logout')
def logout_user(
    request: Request,
    response: Response,
    refresh_token: str | None = None,
    csrf_header: str | None = Header(default=None, alias='X-CSRF-Token'),
    service: AuthService = Depends(get_auth_service),
) -> dict[str, str]:
    require_csrf_for_cookie_auth(request, csrf_header, refresh_token)
    service.logout(refresh_token or request.cookies.get('refresh_token'))
    response.delete_cookie(key='refresh_token', path='/')
    response.delete_cookie(key=CSRF_COOKIE_NAME, path='/')
    return {'detail': 'Logged out successfully'}


@router.post('/signup', response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)) -> User:
    return signup_tourist(payload=payload, db=db)


@router.post('/login', response_model=TokenResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    return login_user_by_role(payload=payload, db=db, response=response)


@router.get('/me', response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post('/verify-email', response_model=EmailVerificationResult)
def verify_email(payload: EmailVerificationRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        user = AuthService(db).verify_email(payload.token)
    except ApplicationError as error:
        _raise_application_error(error)
    return {
        'detail': 'Email verified successfully',
        'email': user.email,
        'role': user.role.value,
        'full_name': user.full_name,
    }


@router.post('/verify-email/resend', status_code=status.HTTP_202_ACCEPTED)
def resend_verification_email(payload: ResendVerificationRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    AuthService(db).resend_email_verification(payload.email)
    return {'detail': 'If that account still needs verification, a new email is on its way.'}


@router.post('/password-reset/request')
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    AuthService(db).issue_password_reset(payload.email)
    return {'detail': 'If the account exists, password reset instructions have been sent'}


@router.post('/password-reset/confirm')
def confirm_password_reset(payload: PasswordResetConfirmRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        AuthService(db).reset_password(payload.token, payload.password, payload.password_confirmation)
    except ApplicationError as error:
        _raise_application_error(error)
    return {'detail': 'Password reset successfully'}
