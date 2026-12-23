from pydantic import BaseModel

from app.features.explore.schemas import LocationResponse


class StaySourceResponse(BaseModel):
    label: str
    url: str
    date: str = ''


class RecognitionResponse(BaseModel):
    title: str
    detail: str
    year: int
    sources: list[StaySourceResponse]


class StayDestinationResponse(BaseModel):
    slug: str
    name: str


class StayResponse(BaseModel):
    slug: str
    name: str
    kind: str
    kind_label: str
    destination: StayDestinationResponse
    area: str
    description: str
    website: str = ''
    location: LocationResponse | None = None
    maps_query: str
    place_slug: str = ''
    altitude_m: int | None = None
    former_name: str = ''
    photo: str = ''
    recognitions: list[RecognitionResponse] = []
    sources: list[StaySourceResponse]


class StayAreaResponse(BaseModel):
    destination: StayDestinationResponse
    name: str
    description: str
    good_for: str
    place_slug: str = ''
    trek_stop: bool = False
    maps_query: str


class StayKindResponse(BaseModel):
    key: str
    label: str
    count: int


class StayDestinationCountResponse(BaseModel):
    slug: str
    name: str
    kind: str
    count: int


class StayGuideResponse(BaseModel):
    notice: str
    kinds: list[StayKindResponse]
    destinations: list[StayDestinationCountResponse]
    stays: list[StayResponse]
    areas: list[StayAreaResponse]
