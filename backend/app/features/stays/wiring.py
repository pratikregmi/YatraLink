"""Composition for the stays feature."""

from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.stays.service import StayService
from app.features.stays.static_catalog import StaticStayCatalog

_service = StayService(stays=StaticStayCatalog(), destinations=StaticDestinationCatalog())


def get_stay_service() -> StayService:
    return _service
