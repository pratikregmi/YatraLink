"""Authentication and account business operations."""

import hashlib
import logging
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.application.exceptions import ApplicationError
from app.application.password_policy import password_policy_error
from app.application.time_utils import to_utc_datetime
from app.config import get_settings
from app.infrastructure.mail.mailer import MailDeliveryError, Mailer, get_mailer
from app.infrastructure.mail.templates import verification_email
from app.infrastructure.repositories.auth_token_repository import AuthTokenRepository
from app.infrastructure.repositories.token_repository import TokenRepository
from app.infrastructure.repositories.user_repository import UserRepository
from app.infrastructure.security.jwt_service import create_access_token, create_refresh_token, decode_refresh_token
from app.infrastructure.security.password_hasher import hash_password, verify_password
from app.models import (
    BloggerProfile,
    BloggerStatus,
    EmailVerificationToken,
    PasswordResetToken,
    Provider,
    ProviderCategory,
    RefreshToken,
    User,
    UserRole,
)


logger = logging.getLogger('yatraone.auth')

ROLE_LABELS = {
    UserRole.TOURIST: 'tourist',
    UserRole.LOCAL_GUIDE: 'local guide',
    UserRole.PROVIDER: 'provider',
    UserRole.ADMIN: 'administrator',
    UserRole.BLOGGER: 'storyteller',
}


@dataclass(frozen=True)
class SessionTokens:
    access_token: str
    refresh_token: str


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


class AuthService:
    def __init__(self, db, mailer: Mailer | None = None):
        self.db = db
        self.settings = get_settings()
        self.users = UserRepository(db)
        self.tokens = TokenRepository(db)
        self.auth_tokens = AuthTokenRepository(db)
        self.mailer = mailer or get_mailer(self.settings)

    @staticmethod
    def hash_one_use_token(token: str) -> str:
        return hashlib.sha256(token.encode('utf-8')).hexdigest()

    def create_user(
        self,
        *,
        full_name: str,
        email: str,
        password: str,
        password_confirmation: str,
        consent_given: bool,
        role: UserRole,
        service_category: ProviderCategory | None = None,
        created_by_user_id: int | None = None,
        commit: bool = True,
    ) -> User:
        if password != password_confirmation:
            raise ApplicationError('Password confirmation does not match', 400)
        if (policy_error := password_policy_error(password)) is not None:
            raise ApplicationError(policy_error, 400)
        if not consent_given:
            raise ApplicationError('Consent is required', 400)
        if role != UserRole.LOCAL_GUIDE and service_category is not None:
            raise ApplicationError('Service category is only valid for guides', 400)

        normalized_email = email.strip().lower()
        if self.users.get_by_email(normalized_email):
            raise ApplicationError('Email already exists', 400)

        now = datetime.now(timezone.utc)
        user = User(
            full_name=full_name.strip(),
            email=normalized_email,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
            consent_at=now,
            email_verified_at=None if self.settings.email_verification_required else now,
            created_by_user_id=created_by_user_id,
        )
        self.users.add(user)
        if role == UserRole.LOCAL_GUIDE:
            # A placeholder profile so the admin can see the sign-up. The guide picks their
            # actual service during onboarding, which replaces these values.
            self.db.add(
                Provider(
                    user_id=user.id,
                    category=service_category or ProviderCategory.GUIDE,
                    bio='Profile pending completion.',
                    years_experience=0,
                ),
            )
        if role == UserRole.BLOGGER:
            # Storytellers start pending: they can sign in, but an admin must approve
            # them before they can upload or publish.
            self.db.add(BloggerProfile(user_id=user.id, status=BloggerStatus.PENDING))
        if commit:
            self.db.commit()
            self.db.refresh(user)
        else:
            self.db.flush()
        return user

    def authenticate(self, email: str, password: str, role: UserRole | None = None) -> User:
        user = self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise ApplicationError('Invalid email or password', 401)
        if role is not None and user.role != role:
            # The password was correct, so naming the account type helps the user without
            # revealing anything to someone who does not know the password.
            label = ROLE_LABELS.get(user.role, 'different')
            raise ApplicationError(f'This email is registered as a {label} account. Choose that account type to log in.', 401)
        if not user.is_active:
            raise ApplicationError('Account is inactive', 401)
        if self.settings.email_verification_required and user.email_verified_at is None:
            raise ApplicationError('Email verification required', 403)
        return user

    def issue_session(self, user: User) -> SessionTokens:
        self.tokens.revoke_active_for_user(user.id)
        access_token = create_access_token(str(user.id))
        refresh_token = create_refresh_token(str(user.id))
        self.tokens.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_refresh_token(refresh_token),
                expires_at=datetime.now(timezone.utc) + timedelta(days=self.settings.jwt_refresh_token_expire_days),
            ),
        )
        self.db.commit()
        return SessionTokens(access_token=access_token, refresh_token=refresh_token)

    def login(self, email: str, password: str, role: UserRole | None = None) -> SessionTokens:
        user = self.authenticate(email, password, role)
        return self.issue_session(user)

    def refresh(self, token_value: str) -> SessionTokens:
        try:
            payload = decode_refresh_token(token_value)
        except Exception as exc:
            raise ApplicationError('Invalid or expired refresh token', 401) from exc
        if payload.get('type') != 'refresh':
            raise ApplicationError('Invalid refresh token type', 401)

        try:
            user_id = int(payload.get('sub'))
        except (TypeError, ValueError) as exc:
            raise ApplicationError('Invalid refresh token subject', 401) from exc

        stored_refresh = self.tokens.get_by_hash(hash_refresh_token(token_value), user_id)
        if stored_refresh is None:
            raise ApplicationError('Refresh token not found', 401)
        if to_utc_datetime(stored_refresh.revoked_at) is not None:
            if stored_refresh.replaced_by_token_hash:
                self.tokens.revoke_all_active_for_user(user_id)
                self.db.commit()
            raise ApplicationError('Refresh token revoked', 401)
        if (to_utc_datetime(stored_refresh.expires_at) or datetime.min.replace(tzinfo=timezone.utc)) <= datetime.now(timezone.utc):
            stored_refresh.revoked_at = datetime.now(timezone.utc)
            self.db.commit()
            raise ApplicationError('Refresh token expired', 401)

        user = self.users.get_by_id(user_id, active_only=True)
        if user is None:
            raise ApplicationError('User not found', 401)

        new_tokens = self.issue_session(user)
        stored_refresh.replaced_by_token_hash = hash_refresh_token(new_tokens.refresh_token)
        self.db.commit()
        return new_tokens

    def logout(self, token_value: str | None) -> None:
        if token_value:
            record = self.tokens.get_by_hash(hash_refresh_token(token_value))
            if record is not None and record.revoked_at is None:
                record.revoked_at = datetime.now(timezone.utc)
                self.db.commit()

    def email_verification_link(self, raw_token: str) -> str:
        return f'{self.settings.public_frontend_url}/verify-email?token={raw_token}'

    def issue_email_verification(self, user: User) -> str:
        """Create a fresh one-use token (invalidating older ones) and email the link.

        Delivery failures are logged, not raised: the account still exists and the
        user can request another email from the sign-in screen.
        """
        now = datetime.now(timezone.utc)
        self.auth_tokens.invalidate_email_tokens(user.id, now)
        raw_token = secrets.token_urlsafe(32)
        self.db.add(
            EmailVerificationToken(
                user_id=user.id,
                token_hash=self.hash_one_use_token(raw_token),
                expires_at=now + timedelta(hours=self.settings.email_verification_token_expire_hours),
                created_at=now,
            ),
        )
        self.db.commit()
        content = verification_email(
            full_name=user.full_name,
            role=user.role,
            link=self.email_verification_link(raw_token),
            expires_hours=self.settings.email_verification_token_expire_hours,
        )
        try:
            self.mailer.send(recipient=user.email, subject=content.subject, body=content.text, html=content.html)
        except MailDeliveryError:
            logger.exception('Verification email delivery failed for user_id=%s', user.id)
        return raw_token

    def resend_email_verification(self, email: str) -> None:
        """Send a new verification email if the account exists and still needs it.

        Always returns silently so the endpoint never reveals whether an email is registered.
        """
        user = self.users.get_by_email(email)
        if user is None or not user.is_active or user.email_verified_at is not None:
            return
        latest = self.auth_tokens.latest_email_verification(user.id)
        if latest is not None:
            sent_at = to_utc_datetime(latest.created_at)
            cooldown = timedelta(seconds=self.settings.email_verification_resend_cooldown_seconds)
            if sent_at is not None and datetime.now(timezone.utc) - sent_at < cooldown:
                return
        self.issue_email_verification(user)

    def verify_email(self, raw_token: str) -> User:
        now = datetime.now(timezone.utc)
        record = self.auth_tokens.get_email_verification(self.hash_one_use_token(raw_token))
        if record is not None and record.used_at is not None:
            owner = self.users.get_by_id(record.user_id)
            if owner is not None and owner.email_verified_at is not None:
                raise ApplicationError('This email address is already verified. You can log in.', 409)
        if record is None or record.used_at is not None or to_utc_datetime(record.expires_at) <= now:
            raise ApplicationError('Invalid or expired email verification token', 400)
        user = self.users.get_by_id(record.user_id)
        if user is None:
            raise ApplicationError('User not found', 404)
        record.used_at = now
        user.email_verified_at = now
        self.db.commit()
        self.db.refresh(user)
        return user

    def issue_password_reset(self, email: str) -> str | None:
        user = self.users.get_by_email(email)
        if user is None:
            return None
        now = datetime.now(timezone.utc)
        self.auth_tokens.invalidate_password_reset_tokens(user.id, now)
        raw_token = secrets.token_urlsafe(32)
        self.db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=self.hash_one_use_token(raw_token),
                expires_at=now + timedelta(hours=self.settings.password_reset_token_expire_hours),
            ),
        )
        self.db.commit()
        self.mailer.send(recipient=user.email, subject='Reset your YatraLink password', body=f'/api/v1/auth/password-reset/confirm?token={raw_token}')
        return raw_token

    def reset_password(self, raw_token: str, password: str, password_confirmation: str) -> None:
        if password != password_confirmation:
            raise ApplicationError('Password confirmation does not match', 400)
        if (policy_error := password_policy_error(password)) is not None:
            raise ApplicationError(policy_error, 400)
        now = datetime.now(timezone.utc)
        record = self.auth_tokens.get_password_reset(self.hash_one_use_token(raw_token))
        if record is None or record.used_at is not None or to_utc_datetime(record.expires_at) <= now:
            raise ApplicationError('Invalid or expired password reset token', 400)
        user = self.users.get_by_id(record.user_id)
        if user is None:
            raise ApplicationError('User not found', 404)
        record.used_at = now
        user.password_hash = hash_password(password)
        self.tokens.revoke_all_active_for_user(user.id)
        self.auth_tokens.invalidate_password_reset_tokens(user.id, now)
        self.db.commit()
