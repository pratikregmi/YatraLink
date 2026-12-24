"""In-memory adapter for the StayCatalog port, backed by the curated stays catalog."""

from app.features.stays.catalog import KIND_LABELS, NOTICE, STAY_AREAS, STAYS, Stay, StayArea


class StaticStayCatalog:
    def all(self) -> tuple[Stay, ...]:
        return tuple(STAYS)

    def areas(self) -> tuple[StayArea, ...]:
        return tuple(STAY_AREAS)

    def kind_labels(self) -> dict[str, str]:
        return dict(KIND_LABELS)

    def notice(self) -> str:
        return NOTICE


class StaticStayCounts:
    """Implements the explore feature's StayCounts port."""

    def __init__(self) -> None:
        self._counts: dict[str, int] = {}
        for stay in STAYS:
            self._counts[stay.destination] = self._counts.get(stay.destination, 0) + 1

    def count_for(self, destination_slug: str) -> int:
        return self._counts.get(destination_slug, 0)
