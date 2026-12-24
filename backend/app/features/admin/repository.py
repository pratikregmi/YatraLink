"""Administrative audit-log persistence operations."""

import json

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domain.models import AdminAuditLog, Booking, Provider, ProviderVerification, Review, User, VerificationStatus


class AuditLogRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(
        self,
        actor_user_id: int,
        action: str,
        target_user_id: int | None = None,
        details: dict[str, object] | None = None,
    ) -> AdminAuditLog:
        log = AdminAuditLog(
            actor_user_id=actor_user_id,
            action=action,
            target_user_id=target_user_id,
            details=json.dumps(details) if details else None,
        )
        self.db.add(log)
        return log

    def list_recent(self) -> list[AdminAuditLog]:
        return self.db.query(AdminAuditLog).order_by(AdminAuditLog.id.desc()).all()


class AdminReportRepository:
    """SQLAlchemy adapter for the AdminReports port."""

    def __init__(self, db: Session):
        self.db = db

    def _grouped(self, column) -> dict[str, int]:
        rows = self.db.query(column, func.count()).group_by(column).all()
        return {getattr(key, 'value', str(key)): int(count) for key, count in rows}

    def overview(self) -> dict[str, object]:
        return {
            'users_by_role': self._grouped(User.role),
            'unverified_emails': self.db.query(func.count(User.id)).filter(User.email_verified_at.is_(None)).scalar() or 0,
            'providers_by_status': self._grouped(Provider.status),
            'pending_verifications': self.db.query(func.count(ProviderVerification.id))
            .filter(ProviderVerification.status == VerificationStatus.PENDING)
            .scalar()
            or 0,
            'bookings_by_status': self._grouped(Booking.status),
            'reviews_total': self.db.query(func.count(Review.id)).scalar() or 0,
            'reviews_hidden': self.db.query(func.count(Review.id)).filter(Review.is_hidden.is_(True)).scalar() or 0,
        }

    def latest_reviews(self, limit: int = 200) -> list[Review]:
        return self.db.query(Review).order_by(Review.id.desc()).limit(limit).all()
