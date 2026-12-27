"""Odd input answers with a clear 4xx, never a server error."""
from datetime import date, timedelta

from tests.test_admin_and_guides import admin_headers, client, onboard, session

HUGE = '9' * 30


def test_ids_too_big_for_the_database_are_not_server_errors() -> None:
    tourist, _ = session('tourist', 'Huge Id Tourist')
    for path in (f'/api/v1/providers/{HUGE}', f'/api/v1/rentals/vehicles/{HUGE}', f'/api/v1/blogs/authors/{HUGE}'):
        response = client.get(path)
        assert response.status_code == 422, (path, response.status_code)
        assert 'out of range' in response.json()['detail']
    for path in (f'/api/v1/plans/{HUGE}', f'/api/v1/bookings/{HUGE}', f'/api/v1/messages/conversations/{HUGE}'):
        assert client.get(path, headers=tourist).status_code == 422, path
    body = {'provider_id': int(HUGE), 'body': 'Hello'}
    assert client.post('/api/v1/messages/conversations', json=body, headers=tourist).status_code == 422


def test_far_future_dates_are_refused_politely() -> None:
    guide, _ = session('guide', 'Far Future Guide')
    provider = onboard(guide)
    client.patch(f"/api/v1/admin/providers/{provider['id']}/review", json={'status': 'approved'}, headers=admin_headers())
    far = '9999-12-31'
    search = client.get('/api/v1/providers', params={'available_from': far, 'available_to': far})
    assert search.status_code == 422 and 'two years' in search.json()['detail']
    busy = client.get(f"/api/v1/providers/{provider['id']}/busy-days", params={'start': far, 'end': far})
    assert busy.status_code == 422

    tourist, _ = session('tourist', 'Far Future Tourist')
    booking = client.post(
        '/api/v1/bookings',
        json={'provider_id': provider['id'], 'start_date': '9999-12-30T00:00:00Z', 'end_date': '9999-12-31T00:00:00Z'},
        headers=tourist,
    )
    assert booking.status_code == 400 and 'two years' in booking.json()['detail']
    past = (date.today() - timedelta(days=10)).isoformat()
    old = client.post(
        '/api/v1/bookings',
        json={'provider_id': provider['id'], 'start_date': f'{past}T00:00:00Z', 'end_date': f'{date.today()}T00:00:00Z'},
        headers=tourist,
    )
    assert old.status_code == 400 and 'today onwards' in old.json()['detail']
