"""Ports of the trip planner: plan storage and the listings a plan can point to."""

from dataclasses import dataclass
from typing import Protocol

from app.domain.models import TripPlan


@dataclass(frozen=True)
class PlanTarget:
    """What a plan item points to, as it is listed right now."""

    kind: str
    ref: str
    title: str
    subtitle: str = ''
    destination_slug: str = ''
    photo: str = ''


class Plans(Protocol):
    def get(self, plan_id: int) -> TripPlan | None: ...

    def list_for_user(self, user_id: int) -> list[TripPlan]: ...

    def count_for_user(self, user_id: int) -> int: ...

    def get_by_share_token(self, token: str) -> TripPlan | None: ...


class PlanTargets(Protocol):
    """Looks a listing up by kind and slug or id. None when it is missing or not public."""

    def resolve(self, kind: str, ref: str) -> PlanTarget | None: ...
