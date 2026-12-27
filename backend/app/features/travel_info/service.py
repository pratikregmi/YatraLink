"""Permits, entry fees, seasons and safety. Framework-free: knowledge comes in through ports."""

from dataclasses import dataclass

from app.core.errors import ApplicationError
from app.features.travel_info.catalog import DestinationSeason, GuideRule, Permit, Season
from app.features.travel_info.ports import KnownDestinations, SafetyCatalog, TravelInfoCatalog
from app.features.travel_info.safety import LocalSafety, Phone, Section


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


@dataclass
class SafetyOverview:
    checked: str
    notice: str
    emergency_numbers: tuple[Phone, ...]
    sections: tuple[Section, ...]


class TravelInfoService:
    def __init__(self, *, catalog: TravelInfoCatalog, destinations: KnownDestinations, safety: SafetyCatalog):
        self.catalog = catalog
        self.destinations = destinations
        self.safety_catalog = safety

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

    # ---------- safety ----------

    def safety(self) -> SafetyOverview:
        return SafetyOverview(
            checked=self.safety_catalog.checked(),
            notice=self.safety_catalog.notice(),
            emergency_numbers=self.safety_catalog.emergency_numbers(),
            sections=self.safety_catalog.sections(),
        )

    def local_safety(self, destinations: list[str]) -> list[LocalSafety]:
        """Tourist Police posts and altitude notes for each place, in the order asked, without repeats."""
        seen: list[str] = []
        for slug in destinations:
            if self._known(slug) not in seen:
                seen.append(slug)
        return [self.safety_catalog.local_for(slug) for slug in seen]
