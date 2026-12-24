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
