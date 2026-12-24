"""Refresh-token persistence operations."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.domain.models import RefreshToken


class TokenRepository:
    def __init__(self, db: Session):
        self.db = db

    def revoke_active_for_user(self, user_id: int) -> None:
        now = datetime.now(timezone.utc)
        records = self.db.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        ).all()
        for record in records:
            record.revoked_at = now

    def add(self, record: RefreshToken) -> RefreshToken:
        self.db.add(record)
        self.db.flush()
        return record

    def get_by_hash(self, token_hash: str, user_id: int | None = None) -> RefreshToken | None:
        query = self.db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash)
        if user_id is not None:
            query = query.filter(RefreshToken.user_id == user_id)
        return query.first()

    def revoke_all_active_for_user(self, user_id: int) -> None:
        self.db.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        ).update({RefreshToken.revoked_at: datetime.now(timezone.utc)}, synchronize_session=False)
