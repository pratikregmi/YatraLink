"""Refresh-cookie and CSRF protection helpers."""

import hmac
import secrets

from fastapi import Header, HTTPException, Request, Response, status

from app.config import get_settings


CSRF_COOKIE_NAME = 'csrf_token'


def set_refresh_cookie(response: Response, refresh_token: str, csrf_token: str | None = None) -> None:
    settings = get_settings()
    csrf_value = csrf_token or secrets.token_urlsafe(32)
    max_age = settings.jwt_refresh_token_expire_days * 24 * 60 * 60
    response.set_cookie(
        key='refresh_token',
        value=refresh_token,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite='lax',
        path='/',
        max_age=max_age,
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_value,
        httponly=False,
        secure=settings.refresh_cookie_secure,
        samesite='lax',
        path='/',
        max_age=max_age,
    )


def require_csrf_for_cookie_auth(
    request: Request,
    csrf_header: str | None = Header(default=None, alias='X-CSRF-Token'),
    token_from_parameter: str | None = None,
) -> None:
    if token_from_parameter is not None or request.cookies.get('refresh_token') is None:
        return
    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
    if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='CSRF validation failed')
