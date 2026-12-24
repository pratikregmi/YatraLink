"""Provider discovery and persistence queries."""

from decimal import Decimal

from sqlalchemy import func, literal
from sqlalchemy.orm import Session, selectinload

from app.domain.models import Provider, ProviderCategory, ProviderServiceArea, ProviderStatus, Review


class ProviderRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, provider_id: int, *, approved_only: bool = False) -> Provider | None:
        query = (
            self.db.query(Provider)
            .options(selectinload(Provider.user), selectinload(Provider.service_areas))
            .filter(Provider.id == provider_id)
        )
        if approved_only:
            query = query.filter(Provider.status == ProviderStatus.APPROVED)
        return query.first()

    def search(
        self,
        *,
        category: ProviderCategory | None = None,
        language: str | None = None,
        region: str | None = None,
        destination: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Provider]:
        query = (
            self.db.query(Provider)
            .options(selectinload(Provider.user), selectinload(Provider.service_areas))
            .filter(Provider.status == ProviderStatus.APPROVED)
        )
        if category is not None:
            query = query.filter(Provider.category == category)
        if language:
            # Languages are stored as a sorted, lower-case, comma-separated list. Wrapping both
            # sides in commas matches whole entries only, so "hindi" never matches "chhindi".
            token = f'%,{language.strip().lower()},%'
            query = query.filter((literal(',') + func.lower(Provider.languages) + literal(',')).like(token))
        if region:
            query = query.filter(Provider.region.ilike(f'%{region.strip()}%'))
        if destination:
            covered = self.db.query(ProviderServiceArea.provider_id).filter(
                ProviderServiceArea.destination_slug == destination,
            )
            query = query.filter(Provider.id.in_(covered))
        if min_price is not None:
            query = query.filter(Provider.daily_rate >= min_price)
        if max_price is not None:
            query = query.filter(Provider.daily_rate <= max_price)
        return query.order_by(Provider.id.desc()).all()

    def list_all(self, status: ProviderStatus | None = None) -> list[Provider]:
        query = self.db.query(Provider).options(selectinload(Provider.user), selectinload(Provider.service_areas))
        if status is not None:
            query = query.filter(Provider.status == status)
        return query.order_by(Provider.id.desc()).all()

    def review_stats(self, provider_ids: list[int]) -> dict[int, tuple[int, float | None]]:
        """Return {provider_id: (visible review count, average rating)} in one query."""
        if not provider_ids:
            return {}
        rows = (
            self.db.query(Review.provider_id, func.count(Review.id), func.avg(Review.rating))
            .filter(Review.provider_id.in_(provider_ids), Review.is_hidden.is_(False))
            .group_by(Review.provider_id)
            .all()
        )
        stats = {provider_id: (0, None) for provider_id in provider_ids}
        for provider_id, count, average in rows:
            stats[provider_id] = (int(count), round(float(average), 2) if average is not None else None)
        return stats

    def replace_service_areas(self, provider: Provider, destination_slugs: list[str]) -> None:
        wanted = list(dict.fromkeys(destination_slugs))
        for area in list(provider.service_areas):
            if area.destination_slug not in wanted:
                provider.service_areas.remove(area)
        existing = {area.destination_slug for area in provider.service_areas}
        for slug in wanted:
            if slug not in existing:
                provider.service_areas.append(ProviderServiceArea(destination_slug=slug))

    def get_by_user_id(self, user_id: int) -> Provider | None:
        return self.db.query(Provider).filter(Provider.user_id == user_id).first()
