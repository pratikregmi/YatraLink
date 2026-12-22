import json
from functools import lru_cache

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = 'yatraone-api'
    api_v1_prefix: str = '/api/v1'
    debug: bool = False
    environment: str = Field(default='development', validation_alias='APP_ENV')
    database_url: str = Field(
        default='sqlite:///./yatraone.db',
        validation_alias='DATABASE_URL',
    )
    # Read as plain text: pydantic-settings 2.3 JSON-decodes list fields before validators
    # run, which crashes on the comma-separated form. Use `backend_cors_origins` for the list.
    backend_cors_origins_raw: str = Field(
        default='http://localhost:5173,http://127.0.0.1:5173',
        validation_alias='BACKEND_CORS_ORIGINS',
    )
    jwt_access_token_secret_key: str = Field(
        default='dev-access-secret-key-change-me',
        validation_alias='JWT_ACCESS_TOKEN_SECRET_KEY',
    )
    jwt_refresh_token_secret_key: str = Field(
        default='dev-refresh-secret-key-change-me',
        validation_alias='JWT_REFRESH_TOKEN_SECRET_KEY',
    )
    jwt_secret_key: str = Field(
        default='dev-jwt-secret-key-change-me',
        validation_alias='JWT_SECRET_KEY',
    )
    secret_key: str = Field(
        default='dev-jwt-secret-key-change-me',
        validation_alias='SECRET_KEY',
    )
    jwt_algorithm: str = Field(
        default='HS256',
        validation_alias='JWT_ALGORITHM',
    )
    jwt_issuer: str = Field(default='yatraone-api', validation_alias='JWT_ISSUER')
    jwt_audience: str = Field(default='yatraone-web', validation_alias='JWT_AUDIENCE')
    jwt_access_token_expire_minutes: int = Field(
        default=15,
        validation_alias='JWT_ACCESS_TOKEN_EXPIRE_MINUTES',
    )
    jwt_refresh_token_expire_days: int = Field(
        default=30,
        validation_alias='JWT_REFRESH_TOKEN_EXPIRE_DAYS',
    )
    email_verification_required: bool = Field(
        default=True,
        validation_alias='EMAIL_VERIFICATION_REQUIRED',
    )
    refresh_cookie_secure: bool = Field(
        default=False,
        validation_alias='REFRESH_COOKIE_SECURE',
    )
    email_verification_token_expire_hours: int = Field(default=24, validation_alias='EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS')
    password_reset_token_expire_hours: int = Field(default=1, validation_alias='PASSWORD_RESET_TOKEN_EXPIRE_HOURS')
    email_verification_resend_cooldown_seconds: int = Field(
        default=60,
        validation_alias='EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS',
    )
    # Public URL of the web app; used to build links inside emails.
    # When unset, the first BACKEND_CORS_ORIGINS entry is used.
    frontend_url: str | None = Field(default=None, validation_alias='FRONTEND_URL')

    # Mail delivery: 'console' prints emails to the server log (development),
    # 'smtp' sends real email, 'memory' keeps them in-process (tests).
    mail_backend: str = Field(default='console', validation_alias='MAIL_BACKEND')
    mail_from_email: str = Field(default='no-reply@yatralink.local', validation_alias='MAIL_FROM_EMAIL')
    mail_from_name: str = Field(default='YatraLink', validation_alias='MAIL_FROM_NAME')
    smtp_host: str | None = Field(default=None, validation_alias='SMTP_HOST')
    smtp_port: int = Field(default=587, validation_alias='SMTP_PORT')
    smtp_username: str | None = Field(default=None, validation_alias='SMTP_USERNAME')
    smtp_password: SecretStr | None = Field(default=None, validation_alias='SMTP_PASSWORD')
    smtp_use_starttls: bool = Field(default=True, validation_alias='SMTP_USE_STARTTLS')
    smtp_use_ssl: bool = Field(default=False, validation_alias='SMTP_USE_SSL')
    smtp_timeout_seconds: int = Field(default=15, validation_alias='SMTP_TIMEOUT_SECONDS')
    # Blog uploads (photos and videos) are written here and served at /api/media.
    # Keep it outside the source tree in production and back it up with the database.
    media_root: str = Field(default='./uploads', validation_alias='MEDIA_ROOT')
    max_image_upload_mb: int = Field(default=8, validation_alias='MAX_IMAGE_UPLOAD_MB')
    max_video_upload_mb: int = Field(default=50, validation_alias='MAX_VIDEO_UPLOAD_MB')

    @property
    def public_frontend_url(self) -> str:
        url = self.frontend_url or (self.backend_cors_origins[0] if self.backend_cors_origins else 'http://localhost:5173')
        return url.rstrip('/')

    @property
    def backend_cors_origins(self) -> list[str]:
        """Accepts a JSON list (["http://a","http://b"]) or a comma-separated string."""
        raw = self.backend_cors_origins_raw.strip()
        if not raw:
            return []
        if raw.startswith('['):
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError('BACKEND_CORS_ORIGINS is not a valid JSON list') from error
            return [str(item).strip().rstrip('/') for item in parsed if str(item).strip()]
        return [item.strip().rstrip('/') for item in raw.split(',') if item.strip()]

    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
    )

    @model_validator(mode='after')
    def validate_production_security(self):
        if self.environment.lower() in {'production', 'prod'}:
            fallback_secrets = {
                'dev-access-secret-key-change-me',
                'dev-refresh-secret-key-change-me',
                'dev-jwt-secret-key-change-me',
            }
            configured_secrets = {
                self.jwt_access_token_secret_key,
                self.jwt_refresh_token_secret_key,
            }
            if configured_secrets & fallback_secrets or any(len(secret) < 32 for secret in configured_secrets):
                raise ValueError(
                    'Production requires explicit JWT secrets of at least 32 characters',
                )
            if not self.refresh_cookie_secure:
                raise ValueError('Production requires REFRESH_COOKIE_SECURE=true')
            if self.mail_backend.lower() != 'smtp':
                raise ValueError('Production requires MAIL_BACKEND=smtp')
        if self.mail_backend.lower() == 'smtp' and not self.smtp_host:
            raise ValueError('MAIL_BACKEND=smtp requires SMTP_HOST')
        if self.mail_backend.lower() not in {'console', 'smtp', 'memory'}:
            raise ValueError('MAIL_BACKEND must be console, smtp or memory')
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
