import json
from functools import lru_cache

from pydantic import Field, field_validator, model_validator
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
    backend_cors_origins: list[str] = Field(
        default_factory=lambda: ['http://localhost:5173', 'http://127.0.0.1:5173'],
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
        default=False,
        validation_alias='EMAIL_VERIFICATION_REQUIRED',
    )
    refresh_cookie_secure: bool = Field(
        default=False,
        validation_alias='REFRESH_COOKIE_SECURE',
    )
    email_verification_token_expire_hours: int = Field(default=24, validation_alias='EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS')
    password_reset_token_expire_hours: int = Field(default=1, validation_alias='PASSWORD_RESET_TOKEN_EXPIRE_HOURS')
    mail_backend: str = Field(default='console', validation_alias='MAIL_BACKEND')

    @field_validator('backend_cors_origins', mode='before')
    @classmethod
    def parse_backend_cors_origins(cls, value):
        if value is None:
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith('['):
                try:
                    parsed = json.loads(stripped)
                    if isinstance(parsed, list):
                        return parsed
                except json.JSONDecodeError:
                    pass
            return [item.strip() for item in stripped.split(',') if item.strip()]
        return value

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
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
