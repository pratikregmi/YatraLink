from typing import Literal

from pydantic import BaseModel

from app.features.explore.schemas import LocationResponse


class FareSourceResponse(BaseModel):
    label: str
    url: str
    published: str


class RideRateResponse(BaseModel):
    mode: Literal['bike', 'car']
    label: str
    per_km: int
    minimum_fare: int | None
    basis: Literal['average', 'cap']
    basis_note: str
    sources: list[FareSourceResponse]


class StartingPointResponse(BaseModel):
    slug: str
    name: str
    location: LocationResponse


class ProviderLinksResponse(BaseModel):
    name: str
    website: str
    bike_page: str
    car_page: str
    android_app: str
    ios_app: str


class RideOptionsResponse(BaseModel):
    currency: str
    road_factor: float
    max_estimate_km: int
    rates: list[RideRateResponse]
    starting_points: list[StartingPointResponse]
    no_ride_destinations: dict[str, str]
    provider: ProviderLinksResponse
