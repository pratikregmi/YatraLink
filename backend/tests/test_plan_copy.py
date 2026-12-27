from tests.test_admin_and_guides import admin_headers
from tests.test_plan_sharing import shared
from tests.test_rentals import owner_with_vehicle
from tests.test_trips import PLANS, add, client, new_plan, session


def share(headers, plan_id: int) -> str:
    response = client.put(f'{PLANS}/{plan_id}/share', headers=headers)
    assert response.status_code == 200, response.text
    return response.json()['share_token']


def copy(token: str, headers=None):
    return client.post(f'{PLANS}/shared/{token}/copy', headers=headers or {})


def test_copy_gives_the_visitor_their_own_private_editable_plan() -> None:
    owner, _ = session('tourist', 'Asha Gurung')
    plan = new_plan(owner, start_date='2027-03-10')
    plan_id = plan['id']
    assert add(owner, plan_id, kind='destination', ref='pokhara', day=1).status_code == 201
    assert add(owner, plan_id, kind='note', note='Boat on Phewa at dawn', day=1).status_code == 201
    assert add(owner, plan_id, kind='culture', ref='tharu', day=3, note='Stick dance night').status_code == 201
    assert add(owner, plan_id, kind='food', ref='momo').status_code == 201
    client.patch(f'{PLANS}/{plan_id}', json={'notes': 'Book the bus a day ahead.'}, headers=owner)
    token = share(owner, plan_id)

    # The link stays read-only for visitors who are not signed in.
    assert copy(token).status_code == 401

    friend, _ = session('tourist', 'Friend Traveler')
    response = copy(token, friend)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body['skipped'] == 0
    mine = body['plan']
    assert mine['id'] != plan_id
    assert mine['title'] == 'Pokhara and Chitwan'
    assert mine['start_date'] == '2027-03-10' and mine['day_count'] == 4
    assert mine['notes'] == 'Book the bus a day ahead.'
    assert mine['share_token'] is None
    assert [(item['day'], item['kind'], item['ref'], item['note']) for item in mine['items']] == [
        (1, 'destination', 'pokhara', ''),
        (1, 'note', '', 'Boat on Phewa at dawn'),
        (3, 'culture', 'tharu', 'Stick dance night'),
        (None, 'food', 'momo', ''),
    ]

    # The copy is the friend's to change, and changing it leaves the original alone.
    assert [summary['id'] for summary in client.get(PLANS, headers=friend).json()] == [mine['id']]
    renamed = client.patch(f"{PLANS}/{mine['id']}", json={'title': 'Our version'}, headers=friend)
    assert renamed.status_code == 200
    moved = client.patch(f"{PLANS}/{mine['id']}/items/{mine['items'][0]['id']}", json={'day': 2}, headers=friend)
    assert moved.status_code == 200
    original = client.get(f'{PLANS}/{plan_id}', headers=owner).json()
    assert original['title'] == 'Pokhara and Chitwan' and original['items'][0]['day'] == 1
    assert shared(token).json()['title'] == 'Pokhara and Chitwan'

    # The owner can't see or change the copy.
    assert client.get(f"{PLANS}/{mine['id']}", headers=owner).status_code == 404


def test_past_dates_are_dropped_and_repeat_titles_are_marked() -> None:
    owner, _ = session('tourist', 'Old Trip Owner')
    plan_id = new_plan(owner, start_date='2020-04-01')['id']
    token = share(owner, plan_id)

    friend, _ = session('tourist', 'Late Reader')
    first = copy(token, friend).json()['plan']
    assert first['start_date'] is None and first['day_count'] == 4
    second = copy(token, friend).json()['plan']
    assert second['title'] == 'Copy of Pokhara and Chitwan'

    # The owner can copy their own plan too, as a starting point for another trip.
    own_copy = copy(token, owner)
    assert own_copy.status_code == 201
    assert own_copy.json()['plan']['title'] == 'Copy of Pokhara and Chitwan'


def test_listings_that_are_gone_are_left_out_and_counted() -> None:
    owner, _ = session('tourist', 'Rental Sharer')
    _, provider, vehicle = owner_with_vehicle()
    plan_id = new_plan(owner)['id']
    assert add(owner, plan_id, kind='vehicle', ref=str(vehicle['id']), day=2).status_code == 201
    assert add(owner, plan_id, kind='guide', ref=str(provider['id']), day=2).status_code == 201
    token = share(owner, plan_id)
    hidden = client.patch(f"/api/v1/admin/rentals/vehicles/{vehicle['id']}/visibility", json={'hidden': True}, headers=admin_headers())
    assert hidden.status_code == 200

    friend, _ = session('tourist', 'Careful Copier')
    body = copy(token, friend).json()
    assert body['skipped'] == 1
    assert [(item['kind'], item['available']) for item in body['plan']['items']] == [('guide', True)]


def test_turned_off_links_and_the_plan_limit() -> None:
    owner, _ = session('tourist', 'Link Switcher')
    plan_id = new_plan(owner)['id']
    token = share(owner, plan_id)
    friend, _ = session('tourist', 'Busy Planner')

    assert client.delete(f'{PLANS}/{plan_id}/share', headers=owner).status_code == 200
    response = copy(token, friend)
    assert response.status_code == 404
    assert client.get(PLANS, headers=friend).json() == []
    for bad in ('short', 'not a token!!' * 3):
        assert copy(bad, friend).status_code == 404

    token = share(owner, plan_id)
    for number in range(20):
        new_plan(friend, title=f'Trip {number}')
    full = copy(token, friend)
    assert full.status_code == 409
    assert 'up to 20' in full.json()['detail']
