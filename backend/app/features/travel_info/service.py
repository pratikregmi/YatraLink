"""Permits, entry fees and seasons. Framework-free: knowledge comes in through ports."""

from dataclasses import dataclass

from app.core.errors import ApplicationError
from app.features.travel_info.catalog import DestinationSeason, GuideRule, Permit, Season
from app.features.travel_info.ports import KnownDestinations, TravelInfoCatalog


@dataclass
class TravelOverview:
    checked: str
    notice: str
    permits: list[Permit]
    guide_rule: GuideRule
    seasons: tuple[Season, ...]
    season_intro: str


@dataclass
class DestinationTravelInfo:
    slug: str
    checked: str
    notice: str
    permits: list[Permit]
    # Set only where the licensed-guide rule applies; `guide_exception` explains a local exception.
    guide_rule: GuideRule | None
    guide_exception: str
    season: DestinationSeason


class TravelInfoService:
    def __init__(self, *, catalog: TravelInfoCatalog, destinations: KnownDestinations):
        self.catalog = catalog
        self.destinations = destinations

    def _known(self, slug: str) -> str:
        if self.destinations.get(slug) is None:
            raise ApplicationError('Destination not found', 404)
        return slug

    def overview(self) -> TravelOverview:
        return TravelOverview(
            checked=self.catalog.checked(),
            notice=self.catalog.notice(),
            permits=list(self.catalog.permits()),
            guide_rule=self.catalog.guide_rule(),
            seasons=self.catalog.seasons(),
            season_intro=self.catalog.season_intro(),
        )

    def permits_for(self, destinations: list[str]) -> list[Permit]:
        wanted = {self._known(slug) for slug in destinations}
        return [permit for permit in self.catalog.permits() if wanted & set(permit.destinations)]

    def destination(self, slug: str) -> DestinationTravelInfo:
        self._known(slug)
        rule = self.catalog.guide_rule()
        applies = slug in rule.destinations
        return DestinationTravelInfo(
            slug=slug,
            checked=self.catalog.checked(),
            notice=self.catalog.notice(),
            permits=self.permits_for([slug]),
            guide_rule=rule if applies else None,
            guide_exception=rule.exceptions.get(slug, '') if applies else '',
            season=self.catalog.season_for(slug),
        )
