"""In-memory adapters for the explore ports, backed by the curated data modules
(catalog, locations, highlights, food, routes)."""

from app.features.explore.catalog import DESTINATIONS, DESTINATIONS_BY_SLUG, SUPPORTED_LANGUAGES, Destination, Place, search_destinations
from app.features.explore.food import CATEGORY_LABELS, DISHES, Dish, dishes_for
from app.features.explore.highlights import HIGHLIGHTS, Highlight
from app.features.explore.locations import (
    DESTINATION_MAPS,
    DESTINATION_SEARCH_AREAS,
    PLACE_LOCATIONS,
    DestinationMap,
    Location,
    destination_maps_query,
    place_maps_query,
)
from app.features.explore.routes import TrekRoute, routes_for


class StaticDestinationCatalog:
    def search(self, query: str | None) -> list[tuple[Destination, list[Place]]]:
        return search_destinations(query)

    def get(self, slug: str) -> Destination | None:
        return DESTINATIONS_BY_SLUG.get(slug)

    def all(self) -> tuple[Destination, ...]:
        return DESTINATIONS

    def map_for(self, slug: str) -> DestinationMap | None:
        return DESTINATION_MAPS.get(slug)

    def place_location(self, place_slug: str) -> Location | None:
        return PLACE_LOCATIONS.get(place_slug)

    def maps_query(self, destination: Destination) -> str:
        return destination_maps_query(destination.slug, destination.name)

    def place_maps_query(self, destination: Destination, place: Place) -> str:
        return place_maps_query(destination.slug, place.slug, place.name)

    def search_area(self, destination_slug: str) -> str:
        return DESTINATION_SEARCH_AREAS.get(destination_slug, 'Nepal')

    def highlights(self, slug: str) -> tuple[Highlight, ...]:
        return HIGHLIGHTS.get(slug, ())

    def routes(self, slug: str) -> list[TrekRoute]:
        return routes_for(slug)

    def languages(self) -> tuple[str, ...]:
        return SUPPORTED_LANGUAGES


class StaticFoodCatalog:
    def all(self) -> tuple[Dish, ...]:
        return DISHES

    def for_destination(self, slug: str) -> list[Dish]:
        return dishes_for(slug)

    def category_labels(self) -> dict[str, str]:
        return CATEGORY_LABELS
