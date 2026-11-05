"""Administrative audit-log persistence operations."""

import json

from sqlalchemy.orm import Session

from app.models import AdminAuditLog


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
