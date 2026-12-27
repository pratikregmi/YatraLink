"""HTTP adapter for the trip planner (mounted at /plans). Plans are private to their owner; a plan
with sharing turned on can also be read, never changed, through its share link."""

from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.clock import to_utc_datetime
from app.core.errors import ApplicationError
from app.domain.models import User
from app.features.auth.dependencies import get_current_user
from app.features.trips.schemas import (
    CopiedPlanResponse,
    ItemCreateRequest,
    ItemMoveRequest,
    ItemResponse,
    ItemUpdateRequest,
    PlanCreateRequest,
    PlanResponse,
    PlanSummaryResponse,
    PlanUpdateRequest,
    SharedItemResponse,
    SharedPlanResponse,
    TargetResponse,
)
from app.features.trips.service import PlanView, TripPlanService
from app.features.trips.wiring import get_trip_plan_service

router = APIRouter()


def _target(entry) -> TargetResponse | None:
    if entry.target is None:
        return None
    return TargetResponse(
        title=entry.target.title,
        subtitle=entry.target.subtitle,
        destination_slug=entry.target.destination_slug,
        photo=entry.target.photo,
    )


def _present(view: PlanView) -> PlanResponse:
    plan = view.plan
    return PlanResponse(
        id=plan.id,
        title=plan.title,
        start_date=plan.start_date,
        day_count=plan.day_count,
        notes=plan.notes or '',
        updated_at=to_utc_datetime(plan.updated_at),
        share_token=plan.share_token,
        items=[
            ItemResponse(
                id=entry.item.id,
                day=entry.item.day,
                kind=entry.item.kind,
                ref=entry.item.ref,
                note=entry.item.note or '',
                available=entry.available,
                target=_target(entry),
            )
            for entry in view.items
        ],
    )


def _run(action: Callable[[], PlanView]) -> PlanResponse:
    try:
        return _present(action())
    except ApplicationError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.get('', response_model=list[PlanSummaryResponse])
def list_plans(
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> list[PlanSummaryResponse]:
    return [
        PlanSummaryResponse(
            id=summary.plan.id,
            title=summary.plan.title,
            start_date=summary.plan.start_date,
            day_count=summary.plan.day_count,
            item_count=summary.item_count,
            places=summary.places,
            updated_at=to_utc_datetime(summary.plan.updated_at),
        )
        for summary in service.list_plans(current_user)
    ]


@router.get('/shared/{token}', response_model=SharedPlanResponse)
def shared_plan(token: str, response: Response, service: TripPlanService = Depends(get_trip_plan_service)) -> SharedPlanResponse:
    """Public: no account needed. Not cached, so turning a link off takes effect at once."""
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Robots-Tag'] = 'noindex'
    try:
        view = service.shared(token)
    except ApplicationError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail, headers={'Cache-Control': 'no-store'}) from error
    plan = view.plan
    owner = plan.owner.full_name.split()[0] if plan.owner and plan.owner.full_name.split() else 'A traveler'
    return SharedPlanResponse(
        title=plan.title,
        start_date=plan.start_date,
        day_count=plan.day_count,
        notes=plan.notes or '',
        owner_first_name=owner,
        updated_at=to_utc_datetime(plan.updated_at),
        items=[
            SharedItemResponse(
                day=entry.item.day,
                kind=entry.item.kind,
                ref=entry.item.ref,
                note=entry.item.note or '',
                available=entry.available,
                target=_target(entry),
            )
            for entry in view.items
        ],
    )


@router.post('/shared/{token}/copy', response_model=CopiedPlanResponse, status_code=status.HTTP_201_CREATED)
def copy_shared_plan(
    token: str,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> CopiedPlanResponse:
    try:
        copied = service.copy_shared(token, current_user)
    except ApplicationError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from error
    return CopiedPlanResponse(plan=_present(copied.view), skipped=copied.skipped)


@router.post('', response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: PlanCreateRequest,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    return _run(lambda: service.create_plan(current_user, title=payload.title, start_date=payload.start_date, day_count=payload.day_count))


@router.get('/{plan_id}', response_model=PlanResponse)
def get_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    return _run(lambda: service.plan(plan_id, current_user))


@router.patch('/{plan_id}', response_model=PlanResponse)
def update_plan(
    plan_id: int,
    payload: PlanUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    changes = payload.model_dump(include=payload.model_fields_set)
    for field in ('title', 'day_count'):
        if field in changes and changes[field] is None:
            raise HTTPException(status_code=422, detail=f'{field} can’t be empty.')
    return _run(lambda: service.update_plan(plan_id, current_user, changes))


@router.delete('/{plan_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> None:
    try:
        service.delete_plan(plan_id, current_user)
    except ApplicationError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.put('/{plan_id}/share', response_model=PlanResponse)
def share_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    return _run(lambda: service.share(plan_id, current_user))


@router.post('/{plan_id}/share/new', response_model=PlanResponse)
def new_share_link(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    return _run(lambda: service.share(plan_id, current_user, new_link=True))


@router.delete('/{plan_id}/share', response_model=PlanResponse)
def stop_sharing(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    return _run(lambda: service.stop_sharing(plan_id, current_user))


@router.post('/{plan_id}/items', response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def add_item(
    plan_id: int,
    payload: ItemCreateRequest,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    return _run(
        lambda: service.add_item(plan_id, current_user, kind=payload.kind, ref=payload.ref, day=payload.day, note=payload.note)
    )


@router.patch('/{plan_id}/items/{item_id}', response_model=PlanResponse)
def update_item(
    plan_id: int,
    item_id: int,
    payload: ItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    changes = payload.model_dump(include=payload.model_fields_set)
    return _run(lambda: service.update_item(plan_id, item_id, current_user, changes))


@router.post('/{plan_id}/items/{item_id}/move', response_model=PlanResponse)
def move_item(
    plan_id: int,
    item_id: int,
    payload: ItemMoveRequest,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    return _run(lambda: service.move_item(plan_id, item_id, current_user, payload.direction))


@router.delete('/{plan_id}/items/{item_id}', response_model=PlanResponse)
def remove_item(
    plan_id: int,
    item_id: int,
    current_user: User = Depends(get_current_user),
    service: TripPlanService = Depends(get_trip_plan_service),
) -> PlanResponse:
    return _run(lambda: service.remove_item(plan_id, item_id, current_user))
