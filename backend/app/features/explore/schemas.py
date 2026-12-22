from typing import Literal

from pydantic import BaseModel


class LocationResponse(BaseModel):
    lat: float
    lng: float
    precision: Literal['point', 'area']


class PlaceResponse(BaseModel):
    slug: str
    name: str
    kind: str
    description: str
    location: LocationResponse | None = None
    maps_query: str = ''


class DestinationSummaryResponse(BaseModel):
    slug: str
    name: str
    region: str
    kind: str
    tagline: str
    tags: list[str]
    place_count: int
    matched_places: list[PlaceResponse] = []


class DestinationDetailResponse(BaseModel):
    slug: str
    name: str
    region: str
    kind: str
    tagline: str
    summary: str
    best_time: str
    getting_there: str
    tags: list[str]
    suggested_services: list[str]
    places: list[PlaceResponse]
    location: LocationResponse | None = None
    map_zoom: int | None = None
    maps_query: str = ''
