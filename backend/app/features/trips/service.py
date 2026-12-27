"""Trip planner: a traveler's private day-by-day plans, with optional read-only share links.
Framework-free: storage comes in through ports."""

import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime

from app.core.clock import utc_now
from app.core.errors import ApplicationError
from app.core.ports import UnitOfWork
from app.domain.models import TripPlan, TripPlanItem, User
from app.features.trips.ports import PlanTarget, Plans, PlanTargets

KINDS = ('destination', 'stay', 'guide', 'vehicle', 'culture', 'food', 'note')
MAX_PLANS = 20
MAX_ITEMS = 120
MAX_DAYS = 30
MAX_TITLE = 120
MAX_NOTE = 500
MAX_PLAN_NOTES = 2000
# token_urlsafe(24) gives 32 characters from 192 random bits.
SHARE_TOKEN_BYTES = 24
SHARE_TOKEN_PATTERN = re.compile(r'^[A-Za-z0-9_-]{20,64}$')


@dataclass
class PlanItemView:
    item: TripPlanItem
    # None for notes. For a listing that is gone or hidden, `available` is False.
    target: PlanTarget | None
    available: bool


@dataclass
class PlanView:
    plan: TripPlan
    items: list[PlanItemView]


@dataclass
class CopiedPlan:
    view: PlanView
    # Listings in the shared plan that are no longer public, so they were left out.
    skipped: int


@dataclass
class PlanSummary:
    plan: TripPlan
    item_count: int
    places: list[str]


def _clean(text: str | None) -> str:
    return (text or '').replace('\r\n', '\n').strip()


class TripPlanService:
    def __init__(
        self,
        *,
        uow: UnitOfWork,
        plans: Plans,
        targets: PlanTargets,
        now: Callable[[], datetime] = utc_now,
    ):
        self.uow = uow
        self.plans = plans
        self.targets = targets
        self.now = now

    # ---------- helpers ----------

    def _own(self, plan_id: int, user: User) -> TripPlan:
        plan = self.plans.get(plan_id)
        # Someone else's plan answers exactly like a missing one.
        if plan is None or plan.user_id != user.id:
            raise ApplicationError('Trip plan not found', 404)
        return plan

    @staticmethod
    def _item(plan: TripPlan, item_id: int) -> TripPlanItem:
        for item in plan.items:
            if item.id == item_id:
                return item
        raise ApplicationError('That item is no longer in this plan.', 404)

    @staticmethod
    def _title(title: str) -> str:
        text = ' '.join(title.split())
        if not text:
            raise ApplicationError('Give your trip a name.', 422)
        if len(text) > MAX_TITLE:
            raise ApplicationError(f'Keep the trip name under {MAX_TITLE} characters.', 422)
        return text

    @staticmethod
    def _day_count(value: int) -> int:
        if not 1 <= value <= MAX_DAYS:
            raise ApplicationError(f'A plan can have 1 to {MAX_DAYS} days.', 422)
        return value

    @staticmethod
    def _check_day(plan: TripPlan, day: int | None) -> int | None:
        if day is not None and not 1 <= day <= plan.day_count:
            raise ApplicationError(f'Pick a day from 1 to {plan.day_count}, or keep it in your ideas.', 422)
        return day

    @staticmethod
    def _note(text: str | None) -> str:
        note = _clean(text)
        if len(note) > MAX_NOTE:
            raise ApplicationError(f'Keep notes under {MAX_NOTE} characters.', 422)
        return note

    @staticmethod
    def _next_position(plan: TripPlan) -> int:
        return max((item.position for item in plan.items), default=0) + 1

    def _touch(self, plan: TripPlan) -> None:
        plan.updated_at = self.now()

    def _view(self, plan: TripPlan) -> PlanView:
        views = []
        for item in sorted(plan.items, key=lambda entry: (entry.day is None, entry.day or 0, entry.position, entry.id)):
            if item.kind == 'note':
                views.append(PlanItemView(item, None, True))
                continue
            target = self.targets.resolve(item.kind, item.ref)
            views.append(PlanItemView(item, target, target is not None))
        return PlanView(plan, views)

    # ---------- plans ----------

    def list_plans(self, user: User) -> list[PlanSummary]:
        summaries = []
        for plan in self.plans.list_for_user(user.id):
            places: list[str] = []
            for item in sorted(plan.items, key=lambda entry: (entry.day is None, entry.day or 0, entry.position)):
                if item.kind != 'destination':
                    continue
                target = self.targets.resolve(item.kind, item.ref)
                if target is not None and target.title not in places:
                    places.append(target.title)
            summaries.append(PlanSummary(plan, len(plan.items), places))
        return summaries

    def create_plan(self, user: User, *, title: str, start_date: date | None = None, day_count: int = 3) -> PlanView:
        if self.plans.count_for_user(user.id) >= MAX_PLANS:
            raise ApplicationError(f'You can keep up to {MAX_PLANS} trip plans. Delete an old one first.', 409)
        now = self.now()
        plan = TripPlan(
            user_id=user.id,
            title=self._title(title),
            start_date=start_date,
            day_count=self._day_count(day_count),
            notes='',
            created_at=now,
            updated_at=now,
        )
        self.uow.add(plan)
        self.uow.commit()
        return self.plan(plan.id, user)

    def plan(self, plan_id: int, user: User) -> PlanView:
        return self._view(self._own(plan_id, user))

    def update_plan(self, plan_id: int, user: User, changes: dict) -> PlanView:
        plan = self._own(plan_id, user)
        if 'title' in changes:
            plan.title = self._title(changes['title'] or '')
        if 'start_date' in changes:
            plan.start_date = changes['start_date']
        if 'notes' in changes:
            notes = _clean(changes['notes'])
            if len(notes) > MAX_PLAN_NOTES:
                raise ApplicationError(f'Keep trip notes under {MAX_PLAN_NOTES} characters.', 422)
            plan.notes = notes
        if 'day_count' in changes:
            plan.day_count = self._day_count(changes['day_count'])
            # Shortening a plan never deletes anything: items from cut days go back to ideas.
            position = self._next_position(plan)
            for item in sorted(plan.items, key=lambda entry: (entry.day or 0, entry.position)):
                if item.day is not None and item.day > plan.day_count:
                    item.day = None
                    item.position = position
                    position += 1
        self._touch(plan)
        self.uow.commit()
        return self.plan(plan.id, user)

    def delete_plan(self, plan_id: int, user: User) -> None:
        self.uow.delete(self._own(plan_id, user))
        self.uow.commit()

    # ---------- items ----------

    def add_item(
        self,
        plan_id: int,
        user: User,
        *,
        kind: str,
        ref: str = '',
        day: int | None = None,
        note: str | None = None,
    ) -> PlanView:
        plan = self._own(plan_id, user)
        if kind not in KINDS:
            raise ApplicationError('That can’t be added to a trip plan.', 422)
        day = self._check_day(plan, day)
        text = self._note(note)
        ref = (ref or '').strip()
        if kind == 'note':
            if not text:
                raise ApplicationError('Write something in the note first.', 422)
            ref = ''
        elif self.targets.resolve(kind, ref) is None:
            raise ApplicationError('That listing isn’t available to add right now.', 422)
        elif any(item.kind == kind and item.ref == ref and item.day == day for item in plan.items):
            # Already there: adding twice from two tabs keeps one.
            return self._view(plan)
        if len(plan.items) >= MAX_ITEMS:
            raise ApplicationError(f'A plan can hold up to {MAX_ITEMS} items.', 409)
        plan.items.append(
            TripPlanItem(kind=kind, ref=ref, day=day, note=text, position=self._next_position(plan), created_at=self.now())
        )
        self._touch(plan)
        self.uow.commit()
        return self.plan(plan.id, user)

    def update_item(self, plan_id: int, item_id: int, user: User, changes: dict) -> PlanView:
        plan = self._own(plan_id, user)
        item = self._item(plan, item_id)
        if 'day' in changes and changes['day'] != item.day:
            item.day = self._check_day(plan, changes['day'])
            item.position = self._next_position(plan)
        if 'note' in changes:
            text = self._note(changes['note'])
            if item.kind == 'note' and not text:
                raise ApplicationError('A note can’t be empty. Remove it instead.', 422)
            item.note = text
        self._touch(plan)
        self.uow.commit()
        return self.plan(plan.id, user)

    def move_item(self, plan_id: int, item_id: int, user: User, direction: str) -> PlanView:
        if direction not in ('up', 'down'):
            raise ApplicationError('Move an item up or down.', 422)
        plan = self._own(plan_id, user)
        item = self._item(plan, item_id)
        same_day = sorted((entry for entry in plan.items if entry.day == item.day), key=lambda entry: (entry.position, entry.id))
        index = same_day.index(item)
        other = index - 1 if direction == 'up' else index + 1
        if 0 <= other < len(same_day):
            # Positions are unique within a plan, so swapping keeps the order well defined.
            neighbour = same_day[other]
            item.position, neighbour.position = neighbour.position, item.position
            self._touch(plan)
            self.uow.commit()
        return self.plan(plan.id, user)

    # ---------- share links ----------

    def share(self, plan_id: int, user: User, *, new_link: bool = False) -> PlanView:
        """Turn the read-only link on. Keeps the current link unless a new one is asked for,
        which stops the old link working."""
        plan = self._own(plan_id, user)
        if plan.share_token is None or new_link:
            plan.share_token = secrets.token_urlsafe(SHARE_TOKEN_BYTES)
            self.uow.commit()
        return self.plan(plan.id, user)

    def stop_sharing(self, plan_id: int, user: User) -> PlanView:
        plan = self._own(plan_id, user)
        if plan.share_token is not None:
            plan.share_token = None
            self.uow.commit()
        return self.plan(plan.id, user)

    def shared(self, token: str) -> PlanView:
        """A plan seen through its share link. A link that was turned off reads like one that never existed."""
        plan = self.plans.get_by_share_token(token) if SHARE_TOKEN_PATTERN.match(token or '') else None
        if plan is None:
            raise ApplicationError('This shared plan isn’t available. The link may have been turned off.', 404)
        return self._view(plan)

    def copy_shared(self, token: str, user: User) -> CopiedPlan:
        """Make the visitor their own private, editable copy of a shared plan. The original and its
        link are untouched, and the copy is not shared."""
        source = self.shared(token)
        if self.plans.count_for_user(user.id) >= MAX_PLANS:
            raise ApplicationError(f'You can keep up to {MAX_PLANS} trip plans. Delete an old one first.', 409)
        original = source.plan
        title = original.title
        if any(plan.title == title for plan in self.plans.list_for_user(user.id)):
            title = f'Copy of {title}'[:MAX_TITLE].rstrip()
        now = self.now()
        # Dates that have already passed are no use to the new traveler.
        start_date = original.start_date if original.start_date and original.start_date >= now.date() else None
        plan = TripPlan(
            user_id=user.id,
            title=title,
            start_date=start_date,
            day_count=original.day_count,
            notes=original.notes or '',
            created_at=now,
            updated_at=now,
        )
        skipped = 0
        for entry in source.items:
            if not entry.available:
                skipped += 1
                continue
            item = entry.item
            plan.items.append(
                TripPlanItem(
                    kind=item.kind,
                    ref=item.ref,
                    day=item.day,
                    note=item.note or '',
                    position=len(plan.items) + 1,
                    created_at=now,
                )
            )
        self.uow.add(plan)
        self.uow.commit()
        return CopiedPlan(self.plan(plan.id, user), skipped)

    def remove_item(self, plan_id: int, item_id: int, user: User) -> PlanView:
        plan = self._own(plan_id, user)
        plan.items.remove(self._item(plan, item_id))
        self._touch(plan)
        self.uow.commit()
        return self.plan(plan.id, user)
