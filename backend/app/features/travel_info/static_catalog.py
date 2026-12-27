"""Adapter: travel info from the in-code catalog."""

from app.features.travel_info import catalog, safety
from app.features.travel_info.catalog import DestinationSeason, GuideRule, Permit, Season
from app.features.travel_info.safety import LocalSafety, Phone, Section


class StaticTravelInfoCatalog:
    def permits(self) -> tuple[Permit, ...]:
        return catalog.PERMITS

    def guide_rule(self) -> GuideRule:
        return catalog.GUIDE_RULE

    def seasons(self) -> tuple[Season, ...]:
        return catalog.SEASONS

    def season_intro(self) -> str:
        return catalog.SEASON_INTRO

    def season_for(self, slug: str) -> DestinationSeason:
        return catalog.season_for(slug)

    def checked(self) -> str:
        return catalog.CHECKED

    def notice(self) -> str:
        return catalog.NOTICE


class StaticSafetyCatalog:
    def emergency_numbers(self) -> tuple[Phone, ...]:
        return safety.EMERGENCY_NUMBERS

    def sections(self) -> tuple[Section, ...]:
        return safety.SECTIONS

    def local_for(self, slug: str) -> LocalSafety:
        return safety.local_for(slug)

    def checked(self) -> str:
        return safety.CHECKED

    def notice(self) -> str:
        return safety.NOTICE
