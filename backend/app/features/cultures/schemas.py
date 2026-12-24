from pydantic import BaseModel


class GarmentResponse(BaseModel):
    name: str
    description: str


class FestivalResponse(BaseModel):
    name: str
    when: str
    description: str


class PlaceRef(BaseModel):
    slug: str
    name: str


class SourceResponse(BaseModel):
    label: str
    url: str


class CommunityResponse(BaseModel):
    slug: str
    zone: str
    zone_label: str
    name: str
    self_name: str
    tagline: str
    intro: str
    homeland: str
    language: str
    women: list[GarmentResponse]
    men: list[GarmentResponse]
    ornaments: str
    worn_today: str
    festivals: list[FestivalResponse]
    arts: list[str]
    destinations: list[PlaceRef]
    meet_note: str
    food_category: str
    photo: str
    gallery: list[str]
    sources: list[SourceResponse]
