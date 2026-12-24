"""Provider verification persistence operations."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domain.models import ProviderVerification, VerificationStatus, VerificationType


class VerificationRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_provider(self, provider_id: int) -> list[ProviderVerification]:
        return (
            self.db.query(ProviderVerification)
            .filter(ProviderVerification.provider_id == provider_id)
            .order_by(ProviderVerification.id)
            .all()
        )

    def list_for_providers(self, provider_ids: list[int]) -> dict[int, list[ProviderVerification]]:
        grouped: dict[int, list[ProviderVerification]] = {}
        if not provider_ids:
            return grouped
        rows = (
            self.db.query(ProviderVerification)
            .filter(ProviderVerification.provider_id.in_(provider_ids))
            .order_by(ProviderVerification.id)
            .all()
        )
        for record in rows:
            grouped.setdefault(record.provider_id, []).append(record)
        return grouped

    def approved_counts(self, provider_ids: list[int]) -> dict[int, int]:
        if not provider_ids:
            return {}
        rows = (
            self.db.query(ProviderVerification.provider_id, func.count(ProviderVerification.id))
            .filter(
                ProviderVerification.provider_id.in_(provider_ids),
                ProviderVerification.status == VerificationStatus.APPROVED,
            )
            .group_by(ProviderVerification.provider_id)
            .all()
        )
        return {provider_id: int(count) for provider_id, count in rows}

    def get(self, verification_id: int) -> ProviderVerification | None:
        return self.db.query(ProviderVerification).filter(ProviderVerification.id == verification_id).first()

    def get_by_type(self, provider_id: int, verification_type: VerificationType) -> ProviderVerification | None:
        return (
            self.db.query(ProviderVerification)
            .filter(
                ProviderVerification.provider_id == provider_id,
                ProviderVerification.verification_type == verification_type,
            )
            .first()
        )
