from datetime import date, datetime, timedelta, timezone

from app.adapters.persistence.database import SessionLocal
from app.domain.models import Booking, BookingStatus, ProviderAvailability
from app.features.providers.service import MAX_CALENDAR_DAYS, MAX_SEARCH_DAYS
from tests.test_admin_and_guides import admin_headers, client, onboard, session

TODAY = datetime.now(timezone.utc).date()


def approved(name: str) -> tuple[dict, int]:
    headers, _ = session('guide', name)
    provider = onboard(headers)
    response = client.patch(f"/api/v1/admin/providers/{provider['id']}/review", json={'status': 'approved'}, headers=admin_headers())
    assert response.status_code == 200, response.text
    return headers, provider['id']


def day(offset: int) -> date:
    return TODAY + timedelta(days=offset)


def book(provider_id: int, first: date, last: date, status: BookingStatus) -> None:
    """A booking straight in the database, as the booking flow stores it (end is midnight after the last day)."""
    tourist_headers, _ = session('tourist', 'Dates Traveler')
    me = client.get('/api/v1/auth/me', headers=tourist_headers).json()
    db = SessionLocal()
    try:
        db.add(
            Booking(
                tourist_id=me['id'],
                provider_id=provider_id,
                status=status,
                start_date=datetime.combine(first, datetime.min.time(), tzinfo=timezone.utc),
                end_date=datetime.combine(last + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc),
                price_snapshot=100,
            ),
        )
        db.commit()
    finally:
        db.close()


def block(provider_id: int, blocked: date) -> None:
    db = SessionLocal()
    try:
        db.add(ProviderAvailability(provider_id=provider_id, day=blocked, is_blocked=True))
        db.commit()
    finally:
        db.close()


def free_ids(first: date, last: date) -> set[int]:
    response = client.get('/api/v1/providers', params={'destination': 'patan', 'available_from': first.isoformat(), 'available_to': last.isoformat()})
    assert response.status_code == 200, response.text
    return {guide['id'] for guide in response.json()}


def test_search_keeps_only_guides_free_on_every_day() -> None:
    _, free = approved('Always Free')
    _, blocked = approved('Blocked Day')
    _, booked = approved('Accepted Booking')
    _, requested = approved('Only Requested')
    block(blocked, day(12))
    book(booked, day(14), day(15), BookingStatus.ACCEPTED)
    book(requested, day(11), day(13), BookingStatus.REQUESTED)

    found = free_ids(day(10), day(16))
    assert free in found and requested in found
    assert blocked not in found and booked not in found

    # A booking that ends the night before the range doesn't count against it.
    assert booked in free_ids(day(16), day(18))
    assert booked not in free_ids(day(15), day(15))
    assert blocked in free_ids(day(13), day(13))

    # Without dates everyone still shows.
    everyone = {g['id'] for g in client.get('/api/v1/providers', params={'destination': 'patan'}).json()}
    assert {free, blocked, booked, requested} <= everyone


def test_search_dates_are_checked() -> None:
    params = {'destination': 'patan'}
    assert client.get('/api/v1/providers', params={**params, 'available_from': day(3).isoformat()}).status_code == 422
    assert client.get('/api/v1/providers', params={**params, 'available_from': day(5).isoformat(), 'available_to': day(4).isoformat()}).status_code == 422
    assert client.get('/api/v1/providers', params={**params, 'available_from': day(-5).isoformat(), 'available_to': day(-4).isoformat()}).status_code == 422
    too_long = {'available_from': day(1).isoformat(), 'available_to': day(MAX_SEARCH_DAYS + 1).isoformat()}
    assert client.get('/api/v1/providers', params={**params, **too_long}).status_code == 422


def test_busy_days_lists_dates_only() -> None:
    _, provider_id = approved('Busy Calendar')
    block(provider_id, day(20))
    book(provider_id, day(22), day(24), BookingStatus.ACCEPTED)
    book(provider_id, day(26), day(27), BookingStatus.REQUESTED)
    book(provider_id, day(28), day(28), BookingStatus.CANCELLED)

    response = client.get(f'/api/v1/providers/{provider_id}/busy-days', params={'start': day(18).isoformat(), 'end': day(30).isoformat()})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['days'] == [d.isoformat() for d in (day(20), day(22), day(23), day(24))]
    assert set(body) == {'start', 'end', 'days'}

    # Clipped to the window asked for.
    clipped = client.get(f'/api/v1/providers/{provider_id}/busy-days', params={'start': day(23).isoformat(), 'end': day(23).isoformat()}).json()
    assert clipped['days'] == [day(23).isoformat()]

    too_long = {'start': day(1).isoformat(), 'end': day(MAX_CALENDAR_DAYS + 1).isoformat()}
    assert client.get(f'/api/v1/providers/{provider_id}/busy-days', params=too_long).status_code == 422
    assert client.get('/api/v1/providers/999999/busy-days', params={'start': day(1).isoformat(), 'end': day(2).isoformat()}).status_code == 404


def test_busy_days_hidden_for_unapproved_guides() -> None:
    headers, _ = session('guide', 'Not Approved Yet')
    provider = onboard(headers)
    response = client.get(f"/api/v1/providers/{provider['id']}/busy-days", params={'start': day(1).isoformat(), 'end': day(2).isoformat()})
    assert response.status_code == 404


def test_new_request_on_booked_days_is_refused() -> None:
    _, provider_id = approved('Fully Booked')
    book(provider_id, day(40), day(41), BookingStatus.ACCEPTED)
    tourist_headers, _ = session('tourist', 'Late Traveler')
    payload = {'provider_id': provider_id, 'notes': None}
    clash = client.post('/api/v1/bookings', json={**payload, 'start_date': f'{day(41)}T00:00:00Z', 'end_date': f'{day(43)}T00:00:00Z'}, headers=tourist_headers)
    assert clash.status_code == 409
    assert 'already booked' in clash.json()['detail']
    after = client.post('/api/v1/bookings', json={**payload, 'start_date': f'{day(42)}T00:00:00Z', 'end_date': f'{day(43)}T00:00:00Z'}, headers=tourist_headers)
    assert after.status_code == 201, after.text
