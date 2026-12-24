"""HTTP adapter for ride options: sourced fare figures, starting points and Pathao links."""

from dataclasses import asdict

from fastapi import APIRouter, Depends

from app.features.explore.schemas import LocationResponse
from app.features.rides.schemas import (
    FareSourceResponse,
    ProviderLinksResponse,
    RideOptionsResponse,
    RideRateResponse,
    StartingPointResponse,
)
from app.features.rides.service import RideService
from app.features.rides.wiring import get_ride_service

router = APIRouter()


@router.get('/options', response_model=RideOptionsResponse)
def ride_options(service: RideService = Depends(get_ride_service)) -> RideOptionsResponse:
    options = service.options()
    return RideOptionsResponse(
        currency=options.currency,
        road_factor=options.road_factor,
        max_estimate_km=options.max_estimate_km,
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
            for rate in options.rates
        ],
        starting_points=[
            StartingPointResponse(slug=point.slug, name=point.name, location=LocationResponse(**asdict(point.location)))
            for point in options.starting_points
        ],
        no_ride_destinations=options.no_ride_destinations,
        provider=ProviderLinksResponse(**asdict(options.provider)),
    )
