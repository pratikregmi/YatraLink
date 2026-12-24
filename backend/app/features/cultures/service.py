"""Nepal's communities and their traditional dress. Framework-free: content comes through ports."""

from app.core.errors import ApplicationError
from app.features.cultures.catalog import Community
from app.features.cultures.ports import CommunityCatalog, KnownDestinations


class CultureService:
    def __init__(self, *, catalog: CommunityCatalog, destinations: KnownDestinations):
        self.catalog = catalog
        self.destinations = destinations

    def communities(self, *, destination: str | None = None) -> list[Community]:
        if destination is not None and self.destinations.get(destination) is None:
            raise ApplicationError('Unknown destination', 404)
        items = self.catalog.all()
        if destination is not None:
            items = tuple(item for item in items if destination in item.destinations)
        return list(items)

    def community(self, slug: str) -> Community:
        community = self.catalog.get(slug)
        if community is None:
            raise ApplicationError('Community not found', 404)
        return community
