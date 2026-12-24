"""Composition for the rides feature."""

from app.features.rides.service import RideService
from app.features.rides.static_catalog import StaticRideCatalog

_service = RideService(catalog=StaticRideCatalog())


def get_ride_service() -> RideService:
    return _service
