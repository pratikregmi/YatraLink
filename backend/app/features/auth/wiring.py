"""Composition for the auth feature: plugs adapters into AuthService."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.mail.wiring import build_notifier
from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.adapters.security.jwt_service import JwtSessionTokens
from app.adapters.security.password_hasher import Argon2PasswordHasher
from app.core.ports import Mailer
from app.features.auth.auth_token_repository import AuthTokenRepository
from app.features.auth.repository import UserRepository
from app.features.auth.service import AuthService
from app.features.auth.token_repository import TokenRepository


def build_auth_service(db: Session, *, mailer: Mailer | None = None) -> AuthService:
    return AuthService(
        uow=SqlAlchemyUnitOfWork(db),
        users=UserRepository(db),
        refresh_tokens=TokenRepository(db),
        one_use_tokens=AuthTokenRepository(db),
        passwords=Argon2PasswordHasher(),
        session_tokens=JwtSessionTokens(),
        notifier=build_notifier(mailer),
    )


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return build_auth_service(db)
