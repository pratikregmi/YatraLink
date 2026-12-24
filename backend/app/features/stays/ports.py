"""Ports of the stays feature."""

from typing import Protocol

from app.features.stays.catalog import Stay, StayArea


class StayCatalog(Protocol):
    def all(self) -> tuple[Stay, ...]: ...

    def areas(self) -> tuple[StayArea, ...]: ...

    def kind_labels(self) -> dict[str, str]: ...

    def notice(self) -> str: ...
