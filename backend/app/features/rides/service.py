"""Ride options use case. Framework-free.

The traveler's own location never reaches this server; the browser measures the
distance and applies these figures.
"""

from dataclasses import dataclass

from app.features.rides.ports import RideCatalog
from app.features.rides.rates import ProviderLinks, RideRate, StartingPoint


@dataclass(frozen=True)
class RideOptions:
    currency: str
    road_factor: float
    max_estimate_km: int
    rates: tuple[RideRate, ...]
    starting_points: tuple[StartingPoint, ...]
    no_ride_destinations: dict[str, str]
    provider: ProviderLinks


class RideService:
    def __init__(self, *, catalog: RideCatalog):
        self.catalog = catalog

    def options(self) -> RideOptions:
        return RideOptions(
            currency='NPR',
            road_factor=self.catalog.road_factor(),
            max_estimate_km=self.catalog.max_estimate_km(),
            rates=self.catalog.rates(),
            starting_points=self.catalog.starting_points(),
            no_ride_destinations=self.catalog.no_ride_destinations(),
            provider=self.catalog.provider(),
        )
