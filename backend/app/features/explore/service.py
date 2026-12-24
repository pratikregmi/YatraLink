"""Explore use cases: find destinations, read one, browse food. Framework-free."""

from dataclasses import dataclass

from app.core.errors import ApplicationError
from app.features.explore.catalog import Destination, Place
from app.features.explore.food import Dish
from app.features.explore.highlights import Highlight
from app.features.explore.locations import DestinationMap
from app.features.explore.ports import DestinationCatalog, FoodCatalog, StayCounts
from app.features.explore.routes import TrekRoute


@dataclass(frozen=True)
class DestinationMatch:
    destination: Destination
    matched_places: list[Place]
    stay_count: int


@dataclass(frozen=True)
class DestinationDetail:
    destination: Destination
    map: DestinationMap | None
    highlights: tuple[Highlight, ...]
    dishes: list[Dish]
    routes: list[TrekRoute]
    stay_count: int


@dataclass(frozen=True)
class FoodGuide:
    category_counts: list[tuple[str, str, int]]
    dishes: list[Dish]


class ExploreService:
    def __init__(self, *, destinations: DestinationCatalog, food: FoodCatalog, stays: StayCounts):
        self.destinations = destinations
        self.food = food
        self.stays = stays

    def search(self, query: str | None) -> list[DestinationMatch]:
        return [
            DestinationMatch(destination, matched, self.stays.count_for(destination.slug))
            for destination, matched in self.destinations.search(query)
        ]

    def destination(self, slug: str) -> DestinationDetail:
        destination = self.destinations.get(slug.lower())
        if destination is None:
            raise ApplicationError('Destination not found', 404)
        return DestinationDetail(
            destination=destination,
            map=self.destinations.map_for(destination.slug),
            highlights=self.destinations.highlights(destination.slug),
            dishes=self.food.for_destination(destination.slug),
            routes=self.destinations.routes(destination.slug),
            stay_count=self.stays.count_for(destination.slug),
        )

    def food_guide(self, *, category: str | None = None, destination: str | None = None) -> FoodGuide:
        everything = self.food.all()
        dishes = [
            dish
            for dish in everything
            if (not category or dish.category == category) and (not destination or destination in dish.destinations)
        ]
        counts = [
            (key, label, sum(1 for dish in everything if dish.category == key))
            for key, label in self.food.category_labels().items()
        ]
        return FoodGuide(category_counts=counts, dishes=dishes)

    def languages(self) -> tuple[str, ...]:
        return self.destinations.languages()
