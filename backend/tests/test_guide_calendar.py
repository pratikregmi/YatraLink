from datetime import timedelta

from app.features.providers.service import MAX_SEARCH_DAYS
from tests.test_admin_and_guides import client, onboard, session
from tests.test_guide_dates import TODAY, approved, day

RANGE = '/api/v1/providers/availability/range'


def blocked_days(headers, first, last) -> list[str]:
    rows = client.get('/api/v1/providers/availability', params={'start': first.isoformat(), 'end': last.isoformat()}, headers=headers).json()
    return [row['day'] for row in rows if row['is_blocked']]


def test_block_and_open_a_range_of_days() -> None:
    headers, provider_id = approved('Trek Leader')
    response = client.put(RANGE, json={'first_day': day(10).isoformat(), 'last_day': day(14).isoformat(), 'is_blocked': True, 'note': 'Manaslu trek'}, headers=headers)
    assert response.status_code == 200, response.text
    assert [row['day'] for row in response.json() if row['is_blocked']] == [day(n).isoformat() for n in range(10, 15)]
    assert {row['note'] for row in response.json()} == {'Manaslu trek'}

    # Travelers searching those dates no longer find the guide; busy days show the whole range.
    busy = client.get(f'/api/v1/providers/{provider_id}/busy-days', params={'start': day(9).isoformat(), 'end': day(15).isoformat()}).json()
    assert busy['days'] == [day(n).isoformat() for n in range(10, 15)]

    # Opening part of it again keeps the rest blocked and drops the note on opened days.
    opened = client.put(RANGE, json={'first_day': day(12).isoformat(), 'last_day': day(13).isoformat(), 'is_blocked': False}, headers=headers)
    assert opened.status_code == 200
    assert blocked_days(headers, day(9), day(15)) == [day(10).isoformat(), day(11).isoformat(), day(14).isoformat()]
    assert all(row['note'] is None for row in opened.json())

    # Blocking over days that are already blocked doesn't duplicate them.
    again = client.put(RANGE, json={'first_day': day(10).isoformat(), 'last_day': day(11).isoformat(), 'is_blocked': True}, headers=headers)
    assert len(again.json()) == 2


def test_opening_days_that_were_never_blocked_stores_nothing() -> None:
    headers, _ = approved('Tidy Calendar')
    response = client.put(RANGE, json={'first_day': day(20).isoformat(), 'last_day': day(22).isoformat(), 'is_blocked': False}, headers=headers)
    assert response.status_code == 200 and response.json() == []


def test_range_rules() -> None:
    headers, _ = approved('Range Rules')
    bad = [
        {'first_day': day(5).isoformat(), 'last_day': day(4).isoformat(), 'is_blocked': True},
        {'first_day': (TODAY - timedelta(days=5)).isoformat(), 'last_day': day(1).isoformat(), 'is_blocked': True},
        {'first_day': day(1).isoformat(), 'last_day': day(MAX_SEARCH_DAYS + 1).isoformat(), 'is_blocked': True},
    ]
    for payload in bad:
        assert client.put(RANGE, json=payload, headers=headers).status_code == 422, payload
    payload = {'first_day': day(1).isoformat(), 'last_day': day(2).isoformat(), 'is_blocked': True}
    assert client.put(RANGE, json=payload).status_code == 401
    tourist, _ = session('tourist', 'Not A Guide')
    assert client.put(RANGE, json=payload, headers=tourist).status_code == 404


def test_pending_guides_can_prepare_their_calendar() -> None:
    headers, _ = session('guide', 'Pending Planner')
    onboard(headers)
    response = client.put(RANGE, json={'first_day': day(3).isoformat(), 'last_day': day(4).isoformat(), 'is_blocked': True}, headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 2
