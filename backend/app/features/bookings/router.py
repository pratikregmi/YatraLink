from fastapi import APIRouter, Depends, HTTPException, status

from app.core.errors import ApplicationError
from app.features.bookings.service import BookingService
from app.features.auth.dependencies import get_current_user
from app.features.bookings.wiring import get_booking_service
from app.domain.models import Booking, User
from app.features.bookings.schemas import BookingCreateRequest, BookingResponse, BookingStatusRequest


router = APIRouter()



def raise_application_error(error: ApplicationError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.post('', response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreateRequest,
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> Booking:
    try:
        return service.create(
            tourist=current_user,
            provider_id=payload.provider_id,
            start_date=payload.start_date,
            end_date=payload.end_date,
            notes=payload.notes,
        )
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.get('', response_model=list[BookingResponse])
def list_bookings(
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> list[Booking]:
    return service.list_for_user(current_user)


@router.get('/{booking_id}', response_model=BookingResponse)
def get_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> Booking:
    try:
        return service.get_for_user(current_user=current_user, booking_id=booking_id)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')


@router.patch('/{booking_id}/status', response_model=BookingResponse)
def change_booking_status(
    booking_id: int,
    payload: BookingStatusRequest,
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> Booking:
    try:
        return service.change_status(actor=current_user, booking_id=booking_id, status=payload.status)
    except ApplicationError as error:
        raise_application_error(error)
    raise AssertionError('unreachable')
