"""Provider verification and trust-level business rules."""

from datetime import datetime, timezone

from app.application.exceptions import ApplicationError
from app.infrastructure.repositories.audit_log_repository import AuditLogRepository
from app.infrastructure.repositories.provider_repository import ProviderRepository
from app.infrastructure.repositories.verification_repository import VerificationRepository
from app.models import ProviderVerification, User, VerificationStatus, VerificationType


class VerificationService:
    def __init__(self, db):
        self.db = db
        self.providers = ProviderRepository(db)
        self.verifications = VerificationRepository(db)
        self.audit_logs = AuditLogRepository(db)

    def list_for_owner(self, *, current_user: User) -> list[ProviderVerification]:
        provider = self.providers.get_by_id(current_user.provider_profile.id) if current_user.provider_profile else None
        if provider is None:
            raise ApplicationError('Provider profile not found', 404)
        return self.verifications.list_for_provider(provider.id)

    def submit(self, *, current_user: User, verification_type: VerificationType, value: str) -> ProviderVerification:
        provider = current_user.provider_profile
        if provider is None:
            raise ApplicationError('Provider profile not found', 404)
        cleaned = value.strip()
        if not cleaned:
            raise ApplicationError('Verification value is required', 400)
        record = self.verifications.get_by_type(provider.id, verification_type)
        if record is None:
            record = ProviderVerification(provider_id=provider.id, verification_type=verification_type, value=cleaned)
            self.db.add(record)
        else:
            record.value = cleaned
            record.status = VerificationStatus.PENDING
            record.review_reason = None
            record.reviewed_by_user_id = None
            record.reviewed_at = None
        self.db.commit()
        self.db.refresh(record)
        return record

    def review(self, *, actor: User, provider_id: int, verification_id: int, status: VerificationStatus, reason: str | None) -> ProviderVerification:
        record = self.verifications.get(verification_id)
        if record is None or record.provider_id != provider_id:
            raise ApplicationError('Verification record not found', 404)
        if status == VerificationStatus.REJECTED and not reason:
            raise ApplicationError('A rejection reason is required', 400)
        record.status = status
        record.review_reason = reason.strip() if reason else None
        record.reviewed_by_user_id = actor.id
        record.reviewed_at = datetime.now(timezone.utc)
        self.audit_logs.add(
            actor.id,
            'provider.verification_reviewed',
            record.provider.user_id,
            {'verification_id': record.id, 'type': record.verification_type.value, 'status': status.value, 'reason': record.review_reason},
        )
        self.db.commit()
        self.db.refresh(record)
        return record

    def trust_level(self, provider_id: int) -> str:
        records = self.verifications.list_for_provider(provider_id)
        approved = sum(record.status == VerificationStatus.APPROVED for record in records)
        return self._level_for(approved)

    def list_for_providers(self, provider_ids: list[int]) -> dict[int, list[ProviderVerification]]:
        return self.verifications.list_for_providers(provider_ids)

    def trust_levels(self, provider_ids: list[int]) -> dict[int, str]:
        """Trust level per provider, from approved verification records, in one query."""
        counts = self.verifications.approved_counts(provider_ids)
        return {provider_id: self._level_for(counts.get(provider_id, 0)) for provider_id in provider_ids}

    @staticmethod
    def _level_for(approved: int) -> str:
        if approved >= 4:
            return 'high'
        if approved >= 2:
            return 'medium'
        if approved >= 1:
            return 'basic'
        return 'unverified'
