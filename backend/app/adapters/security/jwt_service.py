"""JWT creation and decoding adapters."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt

from app.config import get_settings


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    settings = get_settings()
    issued_at = datetime.now(timezone.utc)
    expire = issued_at + (expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes))
    payload = {
        'sub': subject,
        'type': 'access',
        'iat': issued_at,
        'jti': uuid4().hex,
        'exp': expire,
        'iss': settings.jwt_issuer,
        'aud': settings.jwt_audience,
    }
    return jwt.encode(payload, settings.jwt_access_token_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(subject: str, expires_delta: timedelta | None = None) -> str:
    settings = get_settings()
    issued_at = datetime.now(timezone.utc)
    expire = issued_at + (expires_delta or timedelta(days=settings.jwt_refresh_token_expire_days))
    payload = {
        'sub': subject,
        'type': 'refresh',
        'iat': issued_at,
        'jti': uuid4().hex,
        'exp': expire,
        'iss': settings.jwt_issuer,
        'aud': settings.jwt_audience,
    }
    return jwt.encode(payload, settings.jwt_refresh_token_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, object]:
    settings = get_settings()
    return jwt.decode(
        token,
        settings.jwt_access_token_secret_key,
        algorithms=[settings.jwt_algorithm],
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
    )


def decode_refresh_token(token: str) -> dict[str, object]:
    settings = get_settings()
    return jwt.decode(
        token,
        settings.jwt_refresh_token_secret_key,
        algorithms=[settings.jwt_algorithm],
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
    )


class JwtSessionTokens:
    """Implements the SessionTokenIssuer port with signed JWTs."""

    def access_token(self, subject: str) -> str:
        return create_access_token(subject)

    def refresh_token(self, subject: str) -> str:
        return create_refresh_token(subject)

    def decode_refresh_token(self, token: str) -> dict[str, object]:
        return decode_refresh_token(token)
