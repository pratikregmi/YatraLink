from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.application.exceptions import ApplicationError
from app.application.services.booking_service import BookingService
from app.application.services.provider_service import ProviderService
from app.database import SessionLocal
from app.infrastructure.security.password_hasher import hash_password
from app.schemas.bookings import BookingCreateRequest
from app.models import BookingStatus, Provider, ProviderCategory, ProviderStatus, User, UserRole


def email(prefix: str) -> str:
    return f'{prefix}-{uuid4().hex[:10]}@example.com'


def user(db, name: str, role: UserRole) -> User:
    record = User(
        full_name=name,
        email=email(name.lower().replace(' ', '-')),
        password_hash=hash_password('StrongPass123!'),
        role=role,
        is_active=True,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def approved_provider(db, owner: User) -> Provider:
    provider = Provider(
        user_id=owner.id,
        category=ProviderCategory.GUIDE,
        bio='An approved guide with a complete profile.',
        years_experience=8,
        daily_rate=Decimal('100.00'),
        status=ProviderStatus.APPROVED,
    )
    db.add(provider)
    db.commit()
    db.refresh(provider)
    return provider


def test_provider_can_set_and_read_blocked_day() -> None:
    db = SessionLocal()
    try:
        guide = user(db, 'Availability Guide', UserRole.LOCAL_GUIDE)
        service = ProviderService(db)
        service.onboard(
            current_user=guide,
            category=ProviderCategory.GUIDE,
            bio='A guide profile that is long enough.',
            years_experience=4,
            daily_rate=Decimal('80.00'),
        )

        record = service.set_availability(
            current_user=guide,
            day=date(2026, 12, 10),
            is_blocked=True,
            note='Personal leave',
        )
        records = service.list_availability(current_user=guide)

        assert record.is_blocked is True
        assert records[0].day == date(2026, 12, 10)
        assert records[0].note == 'Personal leave'
    finally:
        db.close()


def test_blocked_day_rejects_booking() -> None:
    db = SessionLocal()
    try:
        tourist = user(db, 'Blocked Tourist', UserRole.TOURIST)
        guide = user(db, 'Blocked Guide', UserRole.LOCAL_GUIDE)
        provider = approved_provider(db, guide)
        provider_service = ProviderService(db)
        provider_service.set_availability(
            current_user=guide,
            day=date(2026, 12, 11),
            is_blocked=True,
        )

        with pytest.raises(ApplicationError, match='unavailable'):
            BookingService(db).create(
                tourist=tourist,
                provider_id=provider.id,
                start_date=datetime(2026, 12, 11, tzinfo=timezone.utc),
                end_date=datetime(2026, 12, 12, tzinfo=timezone.utc),
            )
    finally:
        db.close()


def test_accepted_bookings_cannot_overlap_and_other_users_get_404() -> None:
    db = SessionLocal()
    try:
        tourist = user(db, 'Booking Tourist', UserRole.TOURIST)
        other_tourist = user(db, 'Other Tourist', UserRole.TOURIST)
        guide = user(db, 'Booking Guide', UserRole.LOCAL_GUIDE)
        provider = approved_provider(db, guide)
        service = BookingService(db)
        first = service.create(
            tourist=tourist,
            provider_id=provider.id,
            start_date=datetime(2026, 12, 15, tzinfo=timezone.utc),
            end_date=datetime(2026, 12, 17, tzinfo=timezone.utc),
        )
        service.change_status(actor=guide, booking_id=first.id, status=BookingStatus.ACCEPTED)
        second = service.create(
            tourist=other_tourist,
            provider_id=provider.id,
            start_date=datetime(2026, 12, 16, tzinfo=timezone.utc),
            end_date=datetime(2026, 12, 18, tzinfo=timezone.utc),
        )

        with pytest.raises(ApplicationError, match='accepted booking'):
            service.change_status(actor=guide, booking_id=second.id, status=BookingStatus.ACCEPTED)
        with pytest.raises(ApplicationError, match='Booking not found'):
            service.get_for_user(current_user=tourist, booking_id=second.id)
    finally:
        db.close()


def test_provider_cannot_complete_booking_before_end_date() -> None:
    db = SessionLocal()
    try:
        tourist = user(db, 'Early Tourist', UserRole.TOURIST)
        guide = user(db, 'Early Guide', UserRole.LOCAL_GUIDE)
        provider = approved_provider(db, guide)
        service = BookingService(db)
        start = datetime.now(timezone.utc) + timedelta(days=30)
        booking = service.create(tourist=tourist, provider_id=provider.id, start_date=start, end_date=start + timedelta(days=2))
        service.change_status(actor=guide, booking_id=booking.id, status=BookingStatus.ACCEPTED)

        with pytest.raises(ApplicationError, match='after its end date') as error:
            service.change_status(actor=guide, booking_id=booking.id, status=BookingStatus.COMPLETED)
        assert error.value.status_code == 409
        db.refresh(booking)
        assert booking.status == BookingStatus.ACCEPTED
    finally:
        db.close()


def test_provider_can_complete_booking_after_end_date() -> None:
    db = SessionLocal()
    try:
        tourist = user(db, 'Past Tourist', UserRole.TOURIST)
        guide = user(db, 'Past Guide', UserRole.LOCAL_GUIDE)
        provider = approved_provider(db, guide)
        service = BookingService(db)
        start = datetime.now(timezone.utc) - timedelta(days=5)
        booking = service.create(tourist=tourist, provider_id=provider.id, start_date=start, end_date=start + timedelta(days=2))
        service.change_status(actor=guide, booking_id=booking.id, status=BookingStatus.ACCEPTED)

        completed = service.change_status(actor=guide, booking_id=booking.id, status=BookingStatus.COMPLETED)
        assert completed.status == BookingStatus.COMPLETED
    finally:
        db.close()


def test_provider_cannot_book_own_profile() -> None:
    db = SessionLocal()
    try:
        guide = user(db, 'Self Booking Guide', UserRole.LOCAL_GUIDE)
        provider = approved_provider(db, guide)
        start = datetime.now(timezone.utc) + timedelta(days=10)
        with pytest.raises(ApplicationError, match='own provider profile') as error:
            BookingService(db).create(tourist=guide, provider_id=provider.id, start_date=start, end_date=start + timedelta(days=1))
        assert error.value.status_code == 400
    finally:
        db.close()


def test_booking_notes_are_limited_to_2000_characters() -> None:
    start = datetime.now(timezone.utc) + timedelta(days=10)
    base = {'provider_id': 1, 'start_date': start, 'end_date': start + timedelta(days=1)}
    BookingCreateRequest(**base, notes='x' * 2000)
    with pytest.raises(ValidationError):
        BookingCreateRequest(**base, notes='x' * 2001)


def test_only_traveler_accounts_can_request_bookings() -> None:
    db = SessionLocal()
    try:
        guide = user(db, 'Bookable Guide', UserRole.LOCAL_GUIDE)
        other_guide = user(db, 'Curious Guide', UserRole.LOCAL_GUIDE)
        provider = approved_provider(db, guide)
        start = datetime.now(timezone.utc) + timedelta(days=10)
        with pytest.raises(ApplicationError, match='traveler accounts') as error:
            BookingService(db).create(tourist=other_guide, provider_id=provider.id, start_date=start, end_date=start + timedelta(days=1))
        assert error.value.status_code == 403
    finally:
        db.close()
