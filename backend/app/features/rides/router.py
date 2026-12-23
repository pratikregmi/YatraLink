"""Read-only ride options: sourced fare figures, starting points and Pathao links.

The traveler's own location never reaches this server; the browser measures
the distance and applies these figures.
"""

from dataclasses import asdict

from fastapi import APIRouter

from app.features.explore.schemas import LocationResponse
from app.features.rides.rates import (
    MAX_ESTIMATE_KM,
    NO_RIDE_DESTINATIONS,
    PATHAO,
    RIDE_RATES,
    ROAD_FACTOR,
    STARTING_POINTS,
)
from app.features.rides.schemas import (
    FareSourceResponse,
    ProviderLinksResponse,
    RideOptionsResponse,
    RideRateResponse,
    StartingPointResponse,
)

router = APIRouter()


@router.get('/options', response_model=RideOptionsResponse)
def ride_options() -> RideOptionsResponse:
    return RideOptionsResponse(
        currency='NPR',
        road_factor=ROAD_FACTOR,
        max_estimate_km=MAX_ESTIMATE_KM,
        rates=[
            RideRateResponse(
                mode=rate.mode,
                label=rate.label,
                per_km=rate.per_km,
                minimum_fare=rate.minimum_fare,
                basis=rate.basis,
                basis_note=rate.basis_note,
                sources=[FareSourceResponse(**asdict(source)) for source in rate.sources],
            )
            for rate in RIDE_RATES
        ],
        starting_points=[
            StartingPointResponse(
                slug=point.slug,
                name=point.name,
                location=LocationResponse(**asdict(point.location)),
            )
            for point in STARTING_POINTS
        ],
        no_ride_destinations=dict(NO_RIDE_DESTINATIONS),
        provider=ProviderLinksResponse(**asdict(PATHAO)),
    )
