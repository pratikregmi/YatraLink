"""Composition for the cultures feature."""

from app.features.cultures.service import CultureService
from app.features.cultures.static_catalog import StaticCommunityCatalog
from app.features.explore.static_catalog import StaticDestinationCatalog


def get_culture_service() -> CultureService:
    return CultureService(catalog=StaticCommunityCatalog(), destinations=StaticDestinationCatalog())
