from pydantic import BaseModel


class SourceResponse(BaseModel):
    label: str
    url: str


class PlaceRef(BaseModel):
    slug: str
    name: str


class FeeResponse(BaseModel):
    who: str
    amount: str


class PermitResponse(BaseModel):
    slug: str
    name: str
    kind: str
    kind_label: str
    summary: str
    where: str
    fees: list[FeeResponse]
    fee_note: str
    rules: list[str]
    destinations: list[PlaceRef]
    sources: list[SourceResponse]


class GuideRuleResponse(BaseModel):
    text: str
    exception: str = ''
    sources: list[SourceResponse]


class SeasonResponse(BaseModel):
    name: str
    months: list[int]
    description: str


class MonthResponse(BaseModel):
    month: int
    popular: bool
    monsoon: bool
    dry_in_monsoon: bool


class ClimateResponse(BaseModel):
    summer_max: float
    summer_min: float
    summer_rain: float
    winter_max: float
    winter_min: float
    winter_rain: float


class DestinationSeasonResponse(BaseModel):
    best_time: str
    months: list[MonthResponse]
    note: str
    climate: ClimateResponse | None
    sources: list[SourceResponse]


class TravelOverviewResponse(BaseModel):
    checked: str
    notice: str
    permits: list[PermitResponse]
    guide_rule: GuideRuleResponse
    seasons: list[SeasonResponse]
    season_intro: str
    season_sources: list[SourceResponse]


class DestinationTravelInfoResponse(BaseModel):
    destination: PlaceRef
    checked: str
    notice: str
    permits: list[PermitResponse]
    guide_rule: GuideRuleResponse | None
    season: DestinationSeasonResponse


# ---------- safety ----------


class PhoneResponse(BaseModel):
    label: str
    number: str
    tel: str
    note: str


class SafetySectionResponse(BaseModel):
    slug: str
    title: str
    points: list[str]
    warning_title: str
    warnings: list[str]
    sources: list[SourceResponse]


class SafetyOverviewResponse(BaseModel):
    checked: str
    notice: str
    emergency_numbers: list[PhoneResponse]
    emergency_sources: list[SourceResponse]
    tourist_police_office: PhoneResponse
    rescue_office: PhoneResponse
    sections: list[SafetySectionResponse]


class PostResponse(BaseModel):
    place: str
    phone: PhoneResponse | None
    temporary: bool


class AidPostResponse(BaseModel):
    name: str
    altitude_m: int
    note: str


class LocalSafetyResponse(BaseModel):
    destination: PlaceRef
    tourist_police: list[PostResponse]
    high_altitude: bool
    high_altitude_note: str
    aid_post: AidPostResponse | None
    note: str
    sources: list[SourceResponse]
