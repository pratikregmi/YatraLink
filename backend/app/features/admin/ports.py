"""Ports of the admin feature."""

from typing import Protocol

from app.domain.models import AdminAuditLog, Review


class AuditLog(Protocol):
    """Records who changed what. Used by every feature with admin actions."""

    def add(
        self,
        actor_user_id: int,
        action: str,
        target_user_id: int | None = None,
        details: dict[str, object] | None = None,
    ) -> AdminAuditLog: ...

    def list_recent(self) -> list[AdminAuditLog]: ...


class AdminReports(Protocol):
    """Read-only figures for the admin dashboard, counted from real records."""

    def overview(self) -> dict[str, object]: ...

    def latest_reviews(self, limit: int = 200) -> list[Review]: ...
