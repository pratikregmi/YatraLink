"""Find places to stay by destination, kind or free text. Framework-free.

YatraOne takes no bookings for these stays: reservations happen on each stay's own site.
"""

from dataclasses import dataclass

from app.features.explore.catalog import Destination
from app.features.explore.ports import DestinationCatalog
from app.features.stays.catalog import Stay, StayArea
from app.features.stays.ports import StayCatalog


def normalize(text: str) -> str:
    return ' '.join(text.lower().replace('-', ' ').replace('’', "'").split())


@dataclass(frozen=True)
class StaySearch:
    notice: str
    kind_counts: list[tuple[str, str, int]]
    destination_counts: list[tuple[Destination, int]]
    stays: list[Stay]
    areas: list[StayArea]


class StayService:
    def __init__(self, *, stays: StayCatalog, destinations: DestinationCatalog):
        self.stays = stays
        self.destinations = destinations

    def destination(self, slug: str) -> Destination:
        destination = self.destinations.get(slug)
        if destination is None:
            raise KeyError(slug)
        return destination

    def kind_label(self, kind: str) -> str:
        return self.stays.kind_labels()[kind]

    def maps_query(self, name: str, destination_slug: str) -> str:
        return f'{name}, {self.destinations.search_area(destination_slug)}'

    def _matches(self, stay: Stay, needle: str) -> bool:
        destination = self.destination(stay.destination)
        haystack = [
            stay.name,
            stay.area,
            stay.former_name,
            self.kind_label(stay.kind),
            destination.name,
            *destination.aliases,
            *(place.name for place in destination.places if place.slug == stay.place_slug),
        ]
        normalized = [normalize(text) for text in haystack if text]
        return all(any(word in text for text in normalized) for word in needle.split())

    def find(self, *, destination: str | None = None, kind: str | None = None, query: str | None = None) -> StaySearch:
        catalog = self.stays.all()
        order = {stay.slug: index for index, stay in enumerate(catalog)}
        needle = normalize(query) if query and query.strip() else ''
        in_scope = [
            stay
            for stay in catalog
            if (not destination or stay.destination == destination) and (not needle or self._matches(stay, needle))
        ]
        # Stays with a published recognition first, then catalog order.
        stays = sorted(
            (stay for stay in in_scope if not kind or stay.kind == kind),
            key=lambda stay: (0 if stay.recognitions else 1, order[stay.slug]),
        )
        area_destinations = {destination} if destination else {stay.destination for stay in in_scope} if needle else set()
        return StaySearch(
            notice=self.stays.notice(),
            kind_counts=[
                (key, label, sum(1 for stay in in_scope if stay.kind == key)) for key, label in self.stays.kind_labels().items()
            ],
            destination_counts=[
                (item, sum(1 for stay in catalog if stay.destination == item.slug)) for item in self.destinations.all()
            ],
            stays=stays,
            areas=[area for area in self.stays.areas() if area.destination in area_destinations],
        )
