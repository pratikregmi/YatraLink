from tests.test_admin_and_guides import admin_headers, client, session
from tests.test_rentals import owner_with_vehicle

PLANS = '/api/v1/plans'


def new_plan(headers, **body) -> dict:
    response = client.post(PLANS, json={'title': 'Pokhara and Chitwan', 'day_count': 4, **body}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def add(headers, plan_id: int, **body):
    return client.post(f'{PLANS}/{plan_id}/items', json=body, headers=headers)


def test_plans_need_login_and_stay_private() -> None:
    assert client.get(PLANS).status_code == 401
    owner, _ = session('tourist', 'Plan Owner')
    other, _ = session('tourist', 'Someone Else')
    plan = new_plan(owner, start_date='2027-03-10')
    assert plan['title'] == 'Pokhara and Chitwan' and plan['start_date'] == '2027-03-10'
    assert plan['day_count'] == 4 and plan['items'] == []

    # Another traveler sees a plain 404, never the plan.
    assert client.get(f"{PLANS}/{plan['id']}", headers=other).status_code == 404
    assert client.patch(f"{PLANS}/{plan['id']}", json={'title': 'Mine now'}, headers=other).status_code == 404
    assert add(other, plan['id'], kind='destination', ref='pokhara').status_code == 404
    assert client.delete(f"{PLANS}/{plan['id']}", headers=other).status_code == 404
    assert client.get(PLANS, headers=other).json() == []

    listed = client.get(PLANS, headers=owner).json()
    assert [item['id'] for item in listed] == [plan['id']]


def test_adding_places_and_listings_resolves_live_details() -> None:
    headers, _ = session('tourist', 'Plan Builder')
    plan = new_plan(headers)
    plan_id = plan['id']

    assert add(headers, plan_id, kind='destination', ref='pokhara', day=1).status_code == 201
    assert add(headers, plan_id, kind='stay', ref='dwarikas-hotel', day=1).status_code == 201
    assert add(headers, plan_id, kind='culture', ref='tharu', day=3).status_code == 201
    assert add(headers, plan_id, kind='food', ref='momo').status_code == 201
    result = add(headers, plan_id, kind='note', note='  Buy a local SIM at the airport  ', day=1)
    assert result.status_code == 201, result.text

    items = result.json()['items']
    assert [(item['kind'], item['day']) for item in items] == [
        ('destination', 1),
        ('stay', 1),
        ('note', 1),
        ('culture', 3),
        ('food', None),
    ]
    by_kind = {item['kind']: item for item in items}
    assert by_kind['destination']['target']['title'] == 'Pokhara'
    assert by_kind['stay']['target']['destination_slug'] == 'kathmandu'
    assert by_kind['culture']['target']['title'] == 'Tharu culture'
    assert by_kind['note']['target'] is None and by_kind['note']['note'] == 'Buy a local SIM at the airport'
    assert all(item['available'] for item in items)

    # Adding the same thing to the same day twice keeps one.
    again = add(headers, plan_id, kind='destination', ref='pokhara', day=1).json()
    assert len(again['items']) == 5

    summary = client.get(PLANS, headers=headers).json()[0]
    assert summary['item_count'] == 5 and summary['places'] == ['Pokhara']


def test_unknown_or_hidden_listings_cannot_be_added() -> None:
    headers, _ = session('tourist', 'Careful Planner')
    plan_id = new_plan(headers)['id']
    cases = [
        {'kind': 'destination', 'ref': 'atlantis'},
        {'kind': 'stay', 'ref': 'nowhere-inn'},
        {'kind': 'guide', 'ref': '999999'},
        {'kind': 'vehicle', 'ref': 'abc'},
        {'kind': 'note', 'note': '   '},
        {'kind': 'destination', 'ref': 'pokhara', 'day': 9},
    ]
    for body in cases:
        response = add(headers, plan_id, **body)
        assert response.status_code == 422, (body, response.text)
    assert add(headers, plan_id, kind='spaceship', ref='x').status_code == 422

    _, _, unapproved = owner_with_vehicle(approve=False)
    assert add(headers, plan_id, kind='vehicle', ref=str(unapproved['id'])).status_code == 422


def test_vehicle_hidden_later_shows_as_unavailable() -> None:
    headers, _ = session('tourist', 'Rider Planner')
    _, provider, vehicle = owner_with_vehicle()
    plan_id = new_plan(headers)['id']

    added = add(headers, plan_id, kind='vehicle', ref=str(vehicle['id']), day=2)
    assert added.status_code == 201, added.text
    item = added.json()['items'][0]
    assert item['available'] and item['target']['title'] == 'Honda Dio 110'
    assert add(headers, plan_id, kind='guide', ref=str(provider['id']), day=2).status_code == 201

    hidden = client.patch(f"/api/v1/admin/rentals/vehicles/{vehicle['id']}/visibility", json={'hidden': True}, headers=admin_headers())
    assert hidden.status_code == 200
    items = client.get(f'{PLANS}/{plan_id}', headers=headers).json()['items']
    vehicle_item = next(entry for entry in items if entry['kind'] == 'vehicle')
    assert vehicle_item['available'] is False and vehicle_item['target'] is None
    guide_item = next(entry for entry in items if entry['kind'] == 'guide')
    assert guide_item['available'] and guide_item['target']['subtitle']


def test_moving_reordering_and_shortening_keep_every_item() -> None:
    headers, _ = session('tourist', 'Day Shuffler')
    plan_id = new_plan(headers)['id']
    first = add(headers, plan_id, kind='destination', ref='pokhara', day=1).json()['items'][0]['id']
    second = add(headers, plan_id, kind='destination', ref='chitwan', day=1).json()['items'][1]['id']
    late = add(headers, plan_id, kind='destination', ref='lumbini', day=4).json()

    def order(plan: dict) -> list[tuple[int, int | None]]:
        return [(item['id'], item['day']) for item in plan['items']]

    moved = client.post(f'{PLANS}/{plan_id}/items/{second}/move', json={'direction': 'up'}, headers=headers).json()
    assert order(moved)[:2] == [(second, 1), (first, 1)]
    # Moving the top item up again changes nothing.
    same = client.post(f'{PLANS}/{plan_id}/items/{second}/move', json={'direction': 'up'}, headers=headers).json()
    assert order(same) == order(moved)

    to_day_two = client.patch(f'{PLANS}/{plan_id}/items/{first}', json={'day': 2, 'note': 'Boating on Phewa'}, headers=headers).json()
    first_item = next(item for item in to_day_two['items'] if item['id'] == first)
    assert first_item['day'] == 2 and first_item['note'] == 'Boating on Phewa'
    to_ideas = client.patch(f'{PLANS}/{plan_id}/items/{first}', json={'day': None}, headers=headers).json()
    assert next(item for item in to_ideas['items'] if item['id'] == first)['day'] is None

    lumbini = next(item['id'] for item in late['items'] if item['day'] == 4)
    shorter = client.patch(f'{PLANS}/{plan_id}', json={'day_count': 2, 'start_date': None}, headers=headers).json()
    assert shorter['day_count'] == 2 and shorter['start_date'] is None
    assert len(shorter['items']) == 3
    assert next(item for item in shorter['items'] if item['id'] == lumbini)['day'] is None

    removed = client.delete(f'{PLANS}/{plan_id}/items/{second}', headers=headers).json()
    assert second not in [item['id'] for item in removed['items']]
    assert client.delete(f'{PLANS}/{plan_id}', headers=headers).status_code == 204
    assert client.get(f'{PLANS}/{plan_id}', headers=headers).status_code == 404


def test_plan_validation() -> None:
    headers, _ = session('tourist', 'Plan Rules')
    assert client.post(PLANS, json={'title': '   ', 'day_count': 3}, headers=headers).status_code == 422
    assert client.post(PLANS, json={'title': 'Too long', 'day_count': 31}, headers=headers).status_code == 422
    plan_id = new_plan(headers)['id']
    assert client.patch(f'{PLANS}/{plan_id}', json={'title': None}, headers=headers).status_code == 422
    assert client.patch(f'{PLANS}/{plan_id}', json={'notes': 'x' * 2001}, headers=headers).status_code == 422
    note = add(headers, plan_id, kind='note', note='Pack layers').json()['items'][0]['id']
    assert client.patch(f'{PLANS}/{plan_id}/items/{note}', json={'note': ''}, headers=headers).status_code == 422
    assert client.post(f'{PLANS}/{plan_id}/items/{note}/move', json={'direction': 'left'}, headers=headers).status_code == 422
    assert client.patch(f'{PLANS}/{plan_id}/items/99999', json={'day': 1}, headers=headers).status_code == 404
