"""Ports of the cultures feature."""

from typing import Protocol

from app.features.cultures.catalog import Community


class CommunityCatalog(Protocol):
    def all(self) -> tuple[Community, ...]: ...

    def get(self, slug: str) -> Community | None: ...


class KnownDestinations(Protocol):
    def get(self, slug: str) -> object | None: ...
