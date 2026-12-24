"""Adapter: travel info from the in-code catalog."""

from app.features.travel_info import catalog
from app.features.travel_info.catalog import DestinationSeason, GuideRule, Permit, Season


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
