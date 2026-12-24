"""Adapter: the cultures catalog that ships with the code."""

from app.features.cultures.catalog import BY_SLUG, COMMUNITIES, Community


class StaticCommunityCatalog:
    def all(self) -> tuple[Community, ...]:
        return COMMUNITIES

    def get(self, slug: str) -> Community | None:
        return BY_SLUG.get(slug)
