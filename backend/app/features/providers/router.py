"""Provider profile HTTP routes."""

from decimal import Decimal

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.errors import ApplicationError
from app.features.providers.service import ProviderService
from app.features.verifications.service import VerificationService
from app.features.reviews.service import ReviewService
from app.features.auth.dependencies import get_current_user
from app.features.providers.wiring import get_provider_service
from app.features.reviews.wiring import get_review_service
from app.features.verifications.wiring import get_verification_service
from app.domain.models import Provider, ProviderCategory, User
from app.features.providers.schemas import (
    BusyDaysResponse,
    ProviderDiscoveryResponse,
    ProviderOnboardRequest,
    ProviderResponse,
    ProviderServiceAreasRequest,
    ProviderUpdateRequest,
)
from app.features.bookings.schemas import AvailabilityRangeRequest, AvailabilityRequest, AvailabilityResponse
from app.features.verifications.schemas import VerificationResponse, VerificationSubmitRequest
from app.features.reviews.schemas import ReviewCreateRequest, ReviewListResponse, ReviewResponse


router = APIRouter()





@router.get('', response_model=list[ProviderDiscoveryResponse])
def discover_providers(
    category: ProviderCategory | None = Query(default=None),
    language: str | None = Query(default=None, min_length=1, max_length=80),
    region: str | None = Query(default=None, min_length=1, max_length=120),
    destination: str | None = Query(default=None, min_length=1, max_length=80),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    available_from: date | None = Query(default=None),
    available_to: date | None = Query(default=None),
    service: ProviderService = Depends(get_provider_service),
    verification_service: VerificationService = Depends(get_verification_service),
) -> list[dict]:
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=400, detail='min_price cannot exceed max_price')
    try:
        providers = service.discover(
            category=category,
            language=language,
            region=region,
            destination=destination.strip().lower() if destination else None,
            min_price=min_price,
            max_price=max_price,
            free_from=available_from,
            free_until=available_to,
        )
    except ApplicationError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from error
    return _provider_payloads(providers, service, verification_service)


def raise_application_error(error: ApplicationError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


def _provider_payloads(
    providers: list[Provider],
    service: ProviderService,
    verification_service: VerificationService,
) -> list[dict]:
    """Public profile payloads. Trust levels and review stats are loaded in batches."""
    ids = [provider.id for provider in providers]
    trust_levels = verification_service.trust_levels(ids)
    stats = service.review_stats(ids)
    return [
        {
            'id': provider.id,
            'user_id': provider.user_id,
            'full_name': provider.full_name,
            'category': provider.category,
            'bio': provider.bio,
            'years_experience': provider.years_experience,
            'daily_rate': provider.daily_rate,
            'languages': provider.languages,
            'region': provider.region,
            'destinations': provider.destinations,
            'status': provider.status,
            'trust_level': trust_levels[provider.id],
            'review_count': stats[provider.id][0],
            'average_rating': stats[provider.id][1],
        }
        for provider in providers
    ]


@router.post('/onboard', response_model=ProviderResponse, status_code=status.HTTP_201_CREATED)
def onboard_provider(
    payload: ProviderOnboardRequest,
    current_user: User = Depends(get_current_user),
    service: ProviderService = Depends(get_provider_service),
) -> Provider:
    try:
        return service.onboard(
            current_user=current_user,
            category=payload.category,
            bio=payload.bio,
            years_experience=payload.years_experience,
            daily_rate=payload.daily_rate,
            languages=payload.languages,
            region=payload.region,
            destinations=payload.destinations,
        )
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.get('/me', response_model=ProviderDiscoveryResponse)
def get_my_provider_profile(
    current_user: User = Depends(get_current_user),
    service: ProviderService = Depends(get_provider_service),
    verification_service: VerificationService = Depends(get_verification_service),
) -> dict:
    provider = service.get_by_user_id(current_user.id)
    if provider is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Provider profile not found',
        )
    return _provider_payloads([provider], service, verification_service)[0]


@router.patch('/me', response_model=ProviderDiscoveryResponse)
def update_my_provider_profile(
    payload: ProviderUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: ProviderService = Depends(get_provider_service),
    verification_service: VerificationService = Depends(get_verification_service),
) -> dict:
    try:
        provider = service.update_profile(current_user=current_user, changes=payload.model_dump(exclude_unset=True))
    except ApplicationError as error:
        raise_application_error(error)
    return _provider_payloads([provider], service, verification_service)[0]


@router.put('/me/destinations', response_model=ProviderResponse)
def set_my_destinations(
    payload: ProviderServiceAreasRequest,
    current_user: User = Depends(get_current_user),
    service: ProviderService = Depends(get_provider_service),
) -> Provider:
    try:
        return service.set_service_areas(current_user=current_user, destinations=payload.destinations)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.get('/verifications', response_model=list[VerificationResponse])
def list_my_verifications(
    current_user: User = Depends(get_current_user),
    service: VerificationService = Depends(get_verification_service),
):
    try:
        return service.list_for_owner(current_user=current_user)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.post('/verifications', response_model=VerificationResponse, status_code=status.HTTP_201_CREATED)
def submit_verification(
    payload: VerificationSubmitRequest,
    current_user: User = Depends(get_current_user),
    service: VerificationService = Depends(get_verification_service),
):
    try:
        return service.submit(
            current_user=current_user,
            verification_type=payload.verification_type,
            value=payload.value,
        )
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.post('/{provider_id}/reviews', response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def create_provider_review(
    provider_id: int,
    payload: ReviewCreateRequest,
    current_user: User = Depends(get_current_user),
    service: ReviewService = Depends(get_review_service),
):
    try:
        review = service.create(
            tourist=current_user,
            provider_id=provider_id,
            booking_id=payload.booking_id,
            rating=payload.rating,
            comment=payload.comment,
        )
        return review
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.get('/{provider_id}/reviews', response_model=ReviewListResponse)
def list_provider_reviews(provider_id: int, service: ReviewService = Depends(get_review_service)) -> dict:
    reviews, average = service.list_for_provider(provider_id)
    return {'reviews': reviews, 'average_rating': average}


@router.get('/availability', response_model=list[AvailabilityResponse])
def list_my_availability(
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: ProviderService = Depends(get_provider_service),
):
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=400, detail='start cannot be after end')
    try:
        return service.list_availability(current_user=current_user, start=start, end=end)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.put('/availability', response_model=AvailabilityResponse)
def set_my_availability(
    payload: AvailabilityRequest,
    current_user: User = Depends(get_current_user),
    service: ProviderService = Depends(get_provider_service),
):
    try:
        return service.set_availability(
            current_user=current_user,
            day=payload.day,
            is_blocked=payload.is_blocked,
            note=payload.note,
        )
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.put('/availability/range', response_model=list[AvailabilityResponse])
def set_my_availability_range(
    payload: AvailabilityRangeRequest,
    current_user: User = Depends(get_current_user),
    service: ProviderService = Depends(get_provider_service),
):
    try:
        return service.set_availability_range(
            current_user=current_user,
            first=payload.first_day,
            last=payload.last_day,
            is_blocked=payload.is_blocked,
            note=payload.note,
        )
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.get('/{provider_id}/busy-days', response_model=BusyDaysResponse)
def provider_busy_days(
    provider_id: int,
    start: date = Query(),
    end: date = Query(),
    service: ProviderService = Depends(get_provider_service),
) -> BusyDaysResponse:
    try:
        return BusyDaysResponse(start=start, end=end, days=service.busy_days(provider_id, start, end))
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.get('/{provider_id}', response_model=ProviderDiscoveryResponse)
def get_provider(
    provider_id: int,
    service: ProviderService = Depends(get_provider_service),
    verification_service: VerificationService = Depends(get_verification_service),
) -> dict:
    try:
        return _provider_payloads([service.get_approved(provider_id)], service, verification_service)[0]
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')
