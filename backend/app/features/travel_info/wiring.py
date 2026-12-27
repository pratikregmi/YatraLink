"""Composition for the travel-info feature."""

from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.travel_info.service import TravelInfoService
from app.features.travel_info.static_catalog import StaticSafetyCatalog, StaticTravelInfoCatalog


def get_travel_info_service() -> TravelInfoService:
    return TravelInfoService(catalog=StaticTravelInfoCatalog(), destinations=StaticDestinationCatalog(), safety=StaticSafetyCatalog())
