"""Composition for the explore feature."""

from app.features.explore.service import ExploreService
from app.features.explore.static_catalog import StaticDestinationCatalog, StaticFoodCatalog
from app.features.stays.static_catalog import StaticStayCounts

_service = ExploreService(destinations=StaticDestinationCatalog(), food=StaticFoodCatalog(), stays=StaticStayCounts())


def get_explore_service() -> ExploreService:
    return _service
