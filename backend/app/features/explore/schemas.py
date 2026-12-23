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
    stay_count: int = 0
    matched_places: list[PlaceResponse] = []


class HighlightResponse(BaseModel):
    title: str
    kind: str
    when: str
    description: str
    place_slug: str = ''


class DishDestinationResponse(BaseModel):
    slug: str
    name: str


class DishResponse(BaseModel):
    slug: str
    name: str
    local_name: str = ''
    category: str
    category_label: str
    diet: Literal['veg', 'meat', 'both']
    description: str
    where_note: str
    occasion: str = ''
    photo: str = ''
    destinations: list[DishDestinationResponse]


class FoodCategoryResponse(BaseModel):
    key: str
    label: str
    count: int


class FoodGuideResponse(BaseModel):
    categories: list[FoodCategoryResponse]
    dishes: list[DishResponse]


class RouteStageResponse(BaseModel):
    name: str
    note: str
    altitude_m: int | None = None
    approximate: bool = False
    place_slug: str = ''
    destination: str = ''
    side_trip: bool = False
    sleep: bool = True


class RouteNoteSourceResponse(BaseModel):
    label: str
    url: str
    date: str = ''


class RouteNoteResponse(BaseModel):
    title: str
    text: str
    sources: list[RouteNoteSourceResponse] = []


class TrekRouteResponse(BaseModel):
    slug: str
    name: str
    summary: str
    destinations: list[DishDestinationResponse]
    stages: list[RouteStageResponse]
    notes: list[RouteNoteResponse]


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
    highlights: list[HighlightResponse] = []
    dishes: list[DishResponse] = []
    routes: list[TrekRouteResponse] = []
    stay_count: int = 0
