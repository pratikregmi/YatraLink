"""Provider profile HTTP routes."""

from decimal import Decimal

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.application.exceptions import ApplicationError
from app.application.services.provider_service import ProviderService
from app.application.services.verification_service import VerificationService
from app.application.services.review_service import ReviewService
from app.api.v1.endpoints.auth import get_current_user, get_db
from app.models import Provider, ProviderCategory, User
from app.schemas.providers import ProviderDiscoveryResponse, ProviderOnboardRequest, ProviderResponse
from app.schemas.bookings import AvailabilityRequest, AvailabilityResponse
from app.schemas.verifications import VerificationResponse, VerificationSubmitRequest
from app.schemas.reviews import ReviewCreateRequest, ReviewListResponse, ReviewResponse


router = APIRouter()


def get_provider_service(db=Depends(get_db)) -> ProviderService:
    return ProviderService(db)


def get_verification_service(db=Depends(get_db)) -> VerificationService:
    return VerificationService(db)


def get_review_service(db=Depends(get_db)) -> ReviewService:
    return ReviewService(db)


@router.get('', response_model=list[ProviderDiscoveryResponse])
def discover_providers(
    category: ProviderCategory | None = Query(default=None),
    language: str | None = Query(default=None, min_length=1, max_length=80),
    region: str | None = Query(default=None, min_length=1, max_length=120),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    service: ProviderService = Depends(get_provider_service),
    verification_service: VerificationService = Depends(get_verification_service),
) -> list[dict]:
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=400, detail='min_price cannot exceed max_price')
    providers = service.discover(
        category=category,
        language=language,
        region=region,
        min_price=min_price,
        max_price=max_price,
    )
    return [_provider_payload(provider, verification_service) for provider in providers]


def raise_application_error(error: ApplicationError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


def _provider_payload(provider: Provider, verification_service: VerificationService) -> dict:
    return {
        'id': provider.id,
        'user_id': provider.user_id,
        'category': provider.category,
        'bio': provider.bio,
        'years_experience': provider.years_experience,
        'daily_rate': provider.daily_rate,
        'languages': provider.languages,
        'region': provider.region,
        'status': provider.status,
        'trust_level': verification_service.trust_level(provider.id),
    }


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
        )
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.get('/me', response_model=ProviderResponse)
def get_my_provider_profile(
    current_user: User = Depends(get_current_user),
    service: ProviderService = Depends(get_provider_service),
) -> Provider:
    provider = service.get_by_user_id(current_user.id)
    if provider is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Provider profile not found',
        )
    return provider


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


@router.get('/{provider_id}', response_model=ProviderDiscoveryResponse)
def get_provider(
    provider_id: int,
    service: ProviderService = Depends(get_provider_service),
    verification_service: VerificationService = Depends(get_verification_service),
) -> dict:
    try:
        return _provider_payload(service.get_approved(provider_id), verification_service)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')
