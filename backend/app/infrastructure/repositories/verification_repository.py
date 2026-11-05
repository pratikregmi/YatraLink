"""Provider verification persistence operations."""

from sqlalchemy.orm import Session

from app.models import ProviderVerification, VerificationType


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
