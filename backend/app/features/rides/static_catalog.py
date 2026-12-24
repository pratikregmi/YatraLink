"""In-memory adapter for the RideCatalog port, backed by the sourced fare figures."""

from app.features.rides.rates import (
    MAX_ESTIMATE_KM,
    NO_RIDE_DESTINATIONS,
    PATHAO,
    RIDE_RATES,
    ROAD_FACTOR,
    STARTING_POINTS,
    ProviderLinks,
    RideRate,
    StartingPoint,
)


class StaticRideCatalog:
    def rates(self) -> tuple[RideRate, ...]:
        return tuple(RIDE_RATES)

    def starting_points(self) -> tuple[StartingPoint, ...]:
        return tuple(STARTING_POINTS)

    def no_ride_destinations(self) -> dict[str, str]:
        return dict(NO_RIDE_DESTINATIONS)

    def provider(self) -> ProviderLinks:
        return PATHAO

    def road_factor(self) -> float:
        return ROAD_FACTOR

    def max_estimate_km(self) -> int:
        return MAX_ESTIMATE_KM
