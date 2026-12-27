"""HTTP adapter for local experiences (mounted at /experiences and /admin/experiences)."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.errors import ApplicationError
from app.domain.models import Experience, ExperienceBooking, ExperienceCategory, User
from app.features.auth.dependencies import get_current_user, require_admin
from app.features.experiences.schemas import (
    CATEGORY_LABELS,
    ActiveRequest,
    AdminExperienceResponse,
    BookingCreateRequest,
    BookingExperienceRef,
    BookingResponse,
    BookingStatusRequest,
    ExperienceResponse,
    ExperienceWriteRequest,
    GuideRef,
    MyExperienceResponse,
    PlaceRef,
    PlacesResponse,
    ReviewRequest,
    VisibilityRequest,
)
from app.features.experiences.service import ExperienceDetails, ExperienceService, PublicExperience, is_public
from app.features.experiences.wiring import get_experience_service
from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.providers.schemas import display_languages

router = APIRouter()
admin_router = APIRouter()
_destinations = StaticDestinationCatalog()


def _fail(error: ApplicationError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.detail)


def _place(slug: str) -> PlaceRef:
    destination = _destinations.get(slug)
    return PlaceRef(slug=slug, name=destination.name if destination else slug)


def _guide(experience: Experience) -> GuideRef:
    provider = experience.provider
    return GuideRef(provider_id=provider.id, name=provider.user.full_name, languages=display_languages(provider.languages))


def _fields(experience: Experience, trust_level: str) -> dict:
    return {
        'id': experience.id,
        'category': experience.category,
        'category_label': CATEGORY_LABELS[experience.category],
        'title': experience.title,
        'summary': experience.summary,
        'description': experience.description,
        'destination': _place(experience.destination_slug),
        'meeting_point': experience.meeting_point,
        'duration_minutes': experience.duration_minutes,
        'price_per_person': experience.price_per_person,
        'max_group': experience.max_group,
        'weekdays': experience.weekdays,
        'start_time': experience.start_time,
        'includes': experience.includes,
        'guide': _guide(experience),
        'trust_level': trust_level,
    }


def _public(item: PublicExperience) -> ExperienceResponse:
    return ExperienceResponse(**_fields(item.experience, item.trust_level))


def _mine_fields(experience: Experience, trust_level: str) -> dict:
    return {
        **_fields(experience, trust_level),
        'status': experience.status,
        'review_note': experience.review_note,
        'submitted_at': experience.submitted_at,
        'reviewed_at': experience.reviewed_at,
        'is_active': experience.is_active,
        'hidden_by_admin': experience.hidden_by_admin,
        'is_public': is_public(experience),
    }


def _mine(experience: Experience) -> MyExperienceResponse:
    # A guide's own view never shows a trust label; those belong on public pages.
    return MyExperienceResponse(**_mine_fields(experience, 'unverified'))


def _admin(item: PublicExperience) -> AdminExperienceResponse:
    experience = item.experience
    return AdminExperienceResponse(
        **_mine_fields(experience, item.trust_level),
        guide_email=experience.provider.user.email,
        guide_status=experience.provider.status.value,
        created_at=experience.created_at,
    )


def _booking(item: ExperienceBooking) -> BookingResponse:
    experience = item.experience
    return BookingResponse(
        id=item.id,
        status=item.status,
        day=item.day,
        people=item.people,
        price_snapshot=item.price_snapshot,
        notes=item.notes,
        experience=BookingExperienceRef(
            id=experience.id,
            title=experience.title,
            category_label=CATEGORY_LABELS[experience.category],
            destination=_place(experience.destination_slug),
            meeting_point=experience.meeting_point,
            start_time=experience.start_time,
            duration_minutes=experience.duration_minutes,
        ),
        guide=_guide(experience),
        tourist_name=item.tourist.full_name,
        created_at=item.created_at,
    )


def _details(payload: ExperienceWriteRequest) -> ExperienceDetails:
    return ExperienceDetails(
        category=payload.category,
        title=payload.title,
        summary=payload.summary,
        description=payload.description,
        destination_slug=payload.destination_slug,
        meeting_point=payload.meeting_point,
        duration_minutes=payload.duration_minutes,
        price_per_person=payload.price_per_person,
        max_group=payload.max_group,
        weekdays=payload.weekdays,
        start_time=payload.start_time,
        includes=payload.includes,
    )


# ---------- public ----------


@router.get('', response_model=list[ExperienceResponse])
def list_experiences(
    destination: str | None = Query(default=None, max_length=60),
    category: ExperienceCategory | None = None,
    service: ExperienceService = Depends(get_experience_service),
) -> list[ExperienceResponse]:
    return [_public(item) for item in service.public_experiences(destination=destination, category=category)]


@router.get('/mine', response_model=list[MyExperienceResponse])
def my_experiences(user: User = Depends(get_current_user), service: ExperienceService = Depends(get_experience_service)) -> list[MyExperienceResponse]:
    try:
        return [_mine(item) for item in service.my_experiences(user)]
    except ApplicationError as error:
        raise _fail(error) from error


@router.get('/bookings', response_model=list[BookingResponse])
def my_bookings(user: User = Depends(get_current_user), service: ExperienceService = Depends(get_experience_service)) -> list[BookingResponse]:
    return [_booking(item) for item in service.bookings_for(user)]


@router.get('/{experience_id}', response_model=ExperienceResponse)
def get_experience(experience_id: int, service: ExperienceService = Depends(get_experience_service)) -> ExperienceResponse:
    try:
        return _public(service.public_experience(experience_id))
    except ApplicationError as error:
        raise _fail(error) from error


@router.get('/{experience_id}/places', response_model=PlacesResponse)
def places_on(experience_id: int, day: date = Query(), service: ExperienceService = Depends(get_experience_service)) -> PlacesResponse:
    try:
        result = service.places_on(experience_id, day)
    except ApplicationError as error:
        raise _fail(error) from error
    return PlacesResponse(day=result.day, runs=result.runs, places_left=result.places_left)


# ---------- guide: own listings ----------


@router.post('/mine', response_model=MyExperienceResponse, status_code=status.HTTP_201_CREATED)
def add_experience(
    payload: ExperienceWriteRequest,
    user: User = Depends(get_current_user),
    service: ExperienceService = Depends(get_experience_service),
) -> MyExperienceResponse:
    try:
        return _mine(service.add_experience(user, _details(payload)))
    except ApplicationError as error:
        raise _fail(error) from error


@router.put('/mine/{experience_id}', response_model=MyExperienceResponse)
def update_experience(
    experience_id: int,
    payload: ExperienceWriteRequest,
    user: User = Depends(get_current_user),
    service: ExperienceService = Depends(get_experience_service),
) -> MyExperienceResponse:
    try:
        return _mine(service.update_experience(user, experience_id, _details(payload)))
    except ApplicationError as error:
        raise _fail(error) from error


@router.patch('/mine/{experience_id}/active', response_model=MyExperienceResponse)
def set_active(
    experience_id: int,
    payload: ActiveRequest,
    user: User = Depends(get_current_user),
    service: ExperienceService = Depends(get_experience_service),
) -> MyExperienceResponse:
    try:
        return _mine(service.set_active(user, experience_id, payload.is_active))
    except ApplicationError as error:
        raise _fail(error) from error


# ---------- bookings ----------


@router.post('/bookings', response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def request_booking(
    payload: BookingCreateRequest,
    user: User = Depends(get_current_user),
    service: ExperienceService = Depends(get_experience_service),
) -> BookingResponse:
    try:
        booking = service.request(
            tourist=user, experience_id=payload.experience_id, day=payload.day, people=payload.people, notes=payload.notes,
        )
    except ApplicationError as error:
        raise _fail(error) from error
    return _booking(booking)


@router.patch('/bookings/{booking_id}/status', response_model=BookingResponse)
def change_booking_status(
    booking_id: int,
    payload: BookingStatusRequest,
    user: User = Depends(get_current_user),
    service: ExperienceService = Depends(get_experience_service),
) -> BookingResponse:
    try:
        return _booking(service.change_status(actor=user, booking_id=booking_id, status=payload.status))
    except ApplicationError as error:
        raise _fail(error) from error


# ---------- admin (mounted at /admin/experiences) ----------


@admin_router.get('', response_model=list[AdminExperienceResponse])
def admin_experiences(_: User = Depends(require_admin), service: ExperienceService = Depends(get_experience_service)) -> list[AdminExperienceResponse]:
    return [_admin(item) for item in service.admin_experiences()]


@admin_router.get('/review', response_model=list[AdminExperienceResponse])
def admin_review_queue(_: User = Depends(require_admin), service: ExperienceService = Depends(get_experience_service)) -> list[AdminExperienceResponse]:
    return [_admin(item) for item in service.review_queue()]


@admin_router.post('/{experience_id}/review', response_model=AdminExperienceResponse)
def admin_review(
    experience_id: int,
    payload: ReviewRequest,
    current_admin: User = Depends(require_admin),
    service: ExperienceService = Depends(get_experience_service),
) -> AdminExperienceResponse:
    try:
        item = service.review(actor=current_admin, experience_id=experience_id, approve=payload.decision == 'approve', note=payload.note)
    except ApplicationError as error:
        raise _fail(error) from error
    return _admin(item)


@admin_router.patch('/{experience_id}/visibility', response_model=AdminExperienceResponse)
def admin_visibility(
    experience_id: int,
    payload: VisibilityRequest,
    current_admin: User = Depends(require_admin),
    service: ExperienceService = Depends(get_experience_service),
) -> AdminExperienceResponse:
    try:
        return _admin(service.set_hidden_by_admin(actor=current_admin, experience_id=experience_id, hidden=payload.hidden))
    except ApplicationError as error:
        raise _fail(error) from error
