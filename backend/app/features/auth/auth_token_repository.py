"""One-use email verification and password reset token persistence."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.domain.models import EmailVerificationToken, PasswordResetToken


class AuthTokenRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_email_verification(self, token_hash: str) -> EmailVerificationToken | None:
        return self.db.query(EmailVerificationToken).filter(EmailVerificationToken.token_hash == token_hash).first()

    def latest_email_verification(self, user_id: int) -> EmailVerificationToken | None:
        return (
            self.db.query(EmailVerificationToken)
            .filter(EmailVerificationToken.user_id == user_id)
            .order_by(EmailVerificationToken.id.desc())
            .first()
        )

    def get_password_reset(self, token_hash: str) -> PasswordResetToken | None:
        return self.db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_hash).first()

    def invalidate_email_tokens(self, user_id: int, now: datetime) -> None:
        self.db.query(EmailVerificationToken).filter(
            EmailVerificationToken.user_id == user_id,
            EmailVerificationToken.used_at.is_(None),
        ).update({EmailVerificationToken.used_at: now}, synchronize_session=False)

    def invalidate_password_reset_tokens(self, user_id: int, now: datetime) -> None:
        self.db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
        ).update({PasswordResetToken.used_at: now}, synchronize_session=False)
