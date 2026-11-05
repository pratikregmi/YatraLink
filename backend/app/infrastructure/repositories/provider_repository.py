"""Provider discovery and persistence queries."""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Provider, ProviderCategory, ProviderStatus


class ProviderRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, provider_id: int, *, approved_only: bool = False) -> Provider | None:
        query = self.db.query(Provider).filter(Provider.id == provider_id)
        if approved_only:
            query = query.filter(Provider.status == ProviderStatus.APPROVED)
        return query.first()

    def search(
        self,
        *,
        category: ProviderCategory | None = None,
        language: str | None = None,
        region: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Provider]:
        query = self.db.query(Provider).filter(Provider.status == ProviderStatus.APPROVED)
        if category is not None:
            query = query.filter(Provider.category == category)
        if language:
            query = query.filter(Provider.languages.ilike(f'%{language.strip()}%'))
        if region:
            query = query.filter(Provider.region.ilike(f'%{region.strip()}%'))
        if min_price is not None:
            query = query.filter(Provider.daily_rate >= min_price)
        if max_price is not None:
            query = query.filter(Provider.daily_rate <= max_price)
        return query.order_by(Provider.id.desc()).all()
