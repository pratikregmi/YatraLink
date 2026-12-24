"""Provider profile, availability and approval use cases. Framework-free: everything comes in
through ports."""

from datetime import date
from decimal import Decimal

from app.core.errors import ApplicationError
from app.core.ports import Notifier, UnitOfWork
from app.domain.models import Provider, ProviderAvailability, ProviderCategory, ProviderStatus, User, UserRole
from app.features.admin.ports import AuditLog
from app.features.providers.ports import Availability, Providers


PLACEHOLDER_BIO = 'Profile pending completion.'


class ProviderService:
    def __init__(self, *, uow: UnitOfWork, providers: Providers, availability: Availability, audit_logs: AuditLog, notifier: Notifier):
        self.uow = uow
        self.notifications = notifier
        self.audit_logs = audit_logs
        self.providers = providers
        self.availability = availability

    def get_by_user_id(self, user_id: int) -> Provider | None:
        return self.providers.get_by_user_id(user_id)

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
        destinations: list[str] | None = None,
    ) -> Provider:
        if current_user.role not in {UserRole.LOCAL_GUIDE, UserRole.PROVIDER}:
            raise ApplicationError(
                'Tourist accounts cannot offer services. Sign up as a local guide to create a provider profile.',
                403,
            )
        existing_profile = self.get_by_user_id(current_user.id)
        if existing_profile is not None:
            if existing_profile.bio != PLACEHOLDER_BIO:
                raise ApplicationError('Provider profile already exists', 409)
            existing_profile.category = category
            existing_profile.bio = bio.strip()
            existing_profile.years_experience = years_experience
            existing_profile.daily_rate = daily_rate
            existing_profile.languages = ','.join(sorted({item.strip().lower() for item in (languages or []) if item.strip()}))
            existing_profile.region = region.strip() if region else None
            existing_profile.status = ProviderStatus.PENDING
            self.providers.replace_service_areas(existing_profile, destinations or [])
            self.uow.commit()
            self.uow.refresh(existing_profile)
            return existing_profile

        provider = Provider(
            user_id=current_user.id,
            category=category,
            bio=bio.strip(),
            years_experience=years_experience,
            daily_rate=daily_rate,
            languages=','.join(sorted({item.strip().lower() for item in (languages or []) if item.strip()})),
            region=region.strip() if region else None,
        )
        self.providers.replace_service_areas(provider, destinations or [])
        self.uow.add(provider)
        self.uow.commit()
        self.uow.refresh(provider)
        return provider

    def update_profile(self, *, current_user: User, changes: dict) -> Provider:
        """Edit an onboarded profile. A rejected profile goes back to review after an edit."""
        provider = self.get_by_user_id(current_user.id)
        if provider is None:
            raise ApplicationError('Provider profile not found', 404)
        if provider.bio == PLACEHOLDER_BIO:
            raise ApplicationError('Complete your guide profile first', 409)
        if 'category' in changes and changes['category'] is not None:
            provider.category = changes['category']
        if 'bio' in changes and changes['bio'] is not None:
            provider.bio = changes['bio'].strip()
        if 'years_experience' in changes and changes['years_experience'] is not None:
            provider.years_experience = changes['years_experience']
        if 'daily_rate' in changes:
            provider.daily_rate = changes['daily_rate']
        if 'languages' in changes and changes['languages'] is not None:
            provider.languages = ','.join(sorted(set(changes['languages'])))
        if 'destinations' in changes and changes['destinations'] is not None:
            self.providers.replace_service_areas(provider, changes['destinations'])
        if provider.status == ProviderStatus.REJECTED:
            provider.status = ProviderStatus.PENDING
        self.uow.commit()
        self.uow.refresh(provider)
        return provider

    def list_for_admin(self, status: ProviderStatus | None = None) -> list[Provider]:
        return self.providers.list_all(status)

    def set_service_areas(self, *, current_user: User, destinations: list[str]) -> Provider:
        provider = self.get_by_user_id(current_user.id)
        if provider is None:
            raise ApplicationError('Provider profile not found', 404)
        self.providers.replace_service_areas(provider, destinations)
        self.uow.commit()
        self.uow.refresh(provider)
        return provider

    def review_stats(self, provider_ids: list[int]) -> dict[int, tuple[int, float | None]]:
        return self.providers.review_stats(provider_ids)

    def discover(
        self,
        *,
        category: ProviderCategory | None = None,
        language: str | None = None,
        region: str | None = None,
        destination: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Provider]:
        return self.providers.search(
            category=category,
            language=language,
            region=region,
            destination=destination,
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
        self.uow.commit()
        self.uow.refresh(record)
        return record

    def review(self, *, actor: User, provider_id: int, review_status: ProviderStatus) -> Provider:
        provider = self.providers.get_by_id(provider_id)
        if provider is None:
            raise ApplicationError('Provider not found', 404)
        if review_status == ProviderStatus.APPROVED and provider.bio == PLACEHOLDER_BIO:
            raise ApplicationError('This guide has not completed their profile yet', 409)
        changed = provider.status != review_status
        provider.status = review_status
        self.audit_logs.add(actor.id, 'provider.reviewed', provider.user_id, {'status': review_status.value})
        self.uow.commit()
        self.uow.refresh(provider)
        if changed:
            self.notifications.provider_reviewed(provider)
        return provider
