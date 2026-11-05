"""Provider profile and review business operations."""

from app.application.exceptions import ApplicationError
from datetime import date
from decimal import Decimal

from app.infrastructure.repositories.audit_log_repository import AuditLogRepository
from app.infrastructure.repositories.availability_repository import AvailabilityRepository
from app.infrastructure.repositories.provider_repository import ProviderRepository
from app.models import Provider, ProviderAvailability, ProviderCategory, ProviderStatus, User, UserRole


class ProviderService:
    def __init__(self, db):
        self.db = db
        self.audit_logs = AuditLogRepository(db)
        self.providers = ProviderRepository(db)
        self.availability = AvailabilityRepository(db)

    def get_by_user_id(self, user_id: int) -> Provider | None:
        return self.db.query(Provider).filter(Provider.user_id == user_id).first()

    def onboard(
        self,
        *,
        current_user: User,
        category: ProviderCategory,
        bio: str,
        years_experience: int,
        daily_rate,
        languages: list[str] | None = None,
        region: str | None = None,
    ) -> Provider:
        existing_profile = self.get_by_user_id(current_user.id)
        if existing_profile is not None:
            if existing_profile.bio != 'Profile pending completion.':
                raise ApplicationError('Provider profile already exists', 409)
            existing_profile.category = category
            existing_profile.bio = bio.strip()
            existing_profile.years_experience = years_experience
            existing_profile.daily_rate = daily_rate
            existing_profile.languages = ','.join(sorted({item.strip().lower() for item in (languages or []) if item.strip()}))
            existing_profile.region = region.strip() if region else None
            existing_profile.status = ProviderStatus.PENDING
            self.db.commit()
            self.db.refresh(existing_profile)
            return existing_profile

        if current_user.role not in {UserRole.TOURIST, UserRole.LOCAL_GUIDE}:
            raise ApplicationError('This account cannot create a provider profile', 403)

        provider = Provider(
            user_id=current_user.id,
            category=category,
            bio=bio.strip(),
            years_experience=years_experience,
            daily_rate=daily_rate,
            languages=','.join(sorted({item.strip().lower() for item in (languages or []) if item.strip()})),
            region=region.strip() if region else None,
        )
        self.db.add(provider)
        self.db.commit()
        self.db.refresh(provider)
        return provider

    def discover(
        self,
        *,
        category: ProviderCategory | None = None,
        language: str | None = None,
        region: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Provider]:
        return self.providers.search(
            category=category,
            language=language,
            region=region,
            min_price=min_price,
            max_price=max_price,
        )

    def get_approved(self, provider_id: int) -> Provider:
        provider = self.providers.get_by_id(provider_id, approved_only=True)
        if provider is None:
            raise ApplicationError('Approved provider not found', 404)
        return provider

    def list_availability(self, *, current_user: User, start: date | None = None, end: date | None = None) -> list[ProviderAvailability]:
        provider = self.get_by_user_id(current_user.id)
        if provider is None:
            raise ApplicationError('Provider profile not found', 404)
        return self.availability.list_for_provider(provider.id, start, end)

    def set_availability(
        self,
        *,
        current_user: User,
        day: date,
        is_blocked: bool,
        note: str | None = None,
    ) -> ProviderAvailability:
        provider = self.get_by_user_id(current_user.id)
        if provider is None:
            raise ApplicationError('Provider profile not found', 404)
        record = self.availability.get_for_day(provider.id, day)
        if record is None:
            record = self.availability.add(
                ProviderAvailability(
                    provider_id=provider.id,
                    day=day,
                    is_blocked=is_blocked,
                    note=note.strip() if note else None,
                ),
            )
        else:
            record.is_blocked = is_blocked
            record.note = note.strip() if note else None
        self.db.commit()
        self.db.refresh(record)
        return record

    def review(self, *, actor: User, provider_id: int, review_status: ProviderStatus) -> Provider:
        provider = self.db.query(Provider).filter(Provider.id == provider_id).first()
        if provider is None:
            raise ApplicationError('Provider not found', 404)
        provider.status = review_status
        self.audit_logs.add(actor.id, 'provider.reviewed', provider.user_id, {'status': review_status.value})
        self.db.commit()
        self.db.refresh(provider)
        return provider
