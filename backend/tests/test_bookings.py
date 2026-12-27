from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.errors import ApplicationError
from app.adapters.persistence.database import SessionLocal
from app.adapters.security.password_hasher import hash_password
from app.features.bookings.schemas import BookingCreateRequest
from app.domain.models import BookingStatus, Provider, ProviderCategory, ProviderStatus, User, UserRole
from app.features.providers.wiring import build_provider_service
from app.features.bookings.wiring import build_booking_service

# Fixed calendar dates go stale; these stay in the future.
BASE_DAY = (datetime.now(timezone.utc) + timedelta(days=30)).date()


def at(offset: int) -> datetime:
    return datetime.combine(BASE_DAY + timedelta(days=offset), datetime.min.time(), tzinfo=timezone.utc)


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
        service = build_provider_service(db)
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
        provider_service = build_provider_service(db)
        provider_service.set_availability(
            current_user=guide,
            day=BASE_DAY,
            is_blocked=True,
        )

        with pytest.raises(ApplicationError, match='unavailable'):
            build_booking_service(db).create(
                tourist=tourist,
                provider_id=provider.id,
                start_date=at(0),
                end_date=at(1),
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
        service = build_booking_service(db)
        first = service.create(
            tourist=tourist,
            provider_id=provider.id,
            start_date=at(4),
            end_date=at(6),
        )
        # Two overlapping requests can wait side by side; the guide can accept only one.
        second = service.create(
            tourist=other_tourist,
            provider_id=provider.id,
            start_date=at(5),
            end_date=at(7),
        )
        service.change_status(actor=guide, booking_id=first.id, status=BookingStatus.ACCEPTED)
        # Once a booking is accepted, new requests for those days are refused straight away.
        with pytest.raises(ApplicationError, match='already booked'):
            service.create(
                tourist=other_tourist,
                provider_id=provider.id,
                start_date=at(5),
                end_date=at(6),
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
        service = build_booking_service(db)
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
        service = build_booking_service(db)
        start = datetime.now(timezone.utc) - timedelta(days=5)
        # Recorded back when the trip was still ahead.
        service.today = lambda: start.date()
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
            build_booking_service(db).create(tourist=guide, provider_id=provider.id, start_date=start, end_date=start + timedelta(days=1))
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
            build_booking_service(db).create(tourist=other_guide, provider_id=provider.id, start_date=start, end_date=start + timedelta(days=1))
        assert error.value.status_code == 403
    finally:
        db.close()


def test_booking_dates_are_sent_as_utc_so_browsers_show_the_right_day() -> None:
    from tests.test_admin_and_guides import admin_headers, client, onboard, session

    guide, _ = session('guide', 'Date Guide')
    provider = onboard(guide)
    approved = client.patch(f"/api/v1/admin/providers/{provider['id']}/review", json={'status': 'approved'}, headers=admin_headers())
    assert approved.status_code == 200, approved.text
    tourist, _ = session('tourist', 'Date Traveler')
    first = (datetime.now(timezone.utc) + timedelta(days=40)).date()
    created = client.post(
        '/api/v1/bookings',
        json={
            'provider_id': provider['id'],
            'start_date': f'{first}T00:00:00Z',
            'end_date': f'{first + timedelta(days=2)}T00:00:00Z',
        },
        headers=tourist,
    )
    assert created.status_code == 201, created.text
    listed = next(item for item in client.get('/api/v1/bookings', headers=tourist).json() if item['id'] == created.json()['id'])
    for field in ('start_date', 'end_date', 'created_at'):
        parsed = datetime.fromisoformat(listed[field].replace('Z', '+00:00'))
        assert parsed.utcoffset() == timedelta(0), (field, listed[field])
    assert datetime.fromisoformat(listed['start_date'].replace('Z', '+00:00')).date() == first
