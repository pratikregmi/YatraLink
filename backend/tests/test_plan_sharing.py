from tests.test_trips import PLANS, add, client, new_plan, session


def shared(token: str):
    return client.get(f'{PLANS}/shared/{token}')


def test_share_link_shows_the_plan_read_only_without_an_account() -> None:
    owner, _ = session('tourist', 'Mira Sharma')
    plan = new_plan(owner, start_date='2027-03-10')
    plan_id = plan['id']
    assert plan['share_token'] is None
    assert add(owner, plan_id, kind='destination', ref='pokhara', day=1).status_code == 201
    assert add(owner, plan_id, kind='note', note='Sunrise at Sarangkot', day=2).status_code == 201
    client.patch(f'{PLANS}/{plan_id}', json={'notes': 'Pack a rain jacket.'}, headers=owner)

    on = client.put(f'{PLANS}/{plan_id}/share', headers=owner)
    assert on.status_code == 200, on.text
    token = on.json()['share_token']
    assert token and len(token) >= 30

    # Turning it on again keeps the same link.
    assert client.put(f'{PLANS}/{plan_id}/share', headers=owner).json()['share_token'] == token

    response = shared(token)
    assert response.status_code == 200, response.text
    assert response.headers['cache-control'] == 'no-store'
    body = response.json()
    assert body['title'] == 'Pokhara and Chitwan'
    assert body['owner_first_name'] == 'Mira'
    assert body['notes'] == 'Pack a rain jacket.'
    assert [(item['day'], item['kind']) for item in body['items']] == [(1, 'destination'), (2, 'note')]
    assert body['items'][0]['target']['title'] == 'Pokhara'
    # Nothing that identifies the plan, its items or the owner's account.
    assert 'id' not in body and 'share_token' not in body and 'user_id' not in body
    assert all('id' not in item for item in body['items'])
    assert 'Sharma' not in response.text

    # Read-only: the link can't be used to change anything.
    assert client.patch(f'{PLANS}/shared/{token}', json={'title': 'x'}).status_code in (401, 404, 405)


def test_only_the_owner_controls_the_link() -> None:
    owner, _ = session('tourist', 'Link Owner')
    other, _ = session('tourist', 'Not Owner')
    plan_id = new_plan(owner)['id']
    assert client.put(f'{PLANS}/{plan_id}/share').status_code == 401
    assert client.put(f'{PLANS}/{plan_id}/share', headers=other).status_code == 404
    token = client.put(f'{PLANS}/{plan_id}/share', headers=owner).json()['share_token']
    assert client.delete(f'{PLANS}/{plan_id}/share', headers=other).status_code == 404
    assert client.post(f'{PLANS}/{plan_id}/share/new', headers=other).status_code == 404
    assert shared(token).status_code == 200
    # Someone holding the link still can't open the owner's private plan endpoints.
    assert client.get(f'{PLANS}/{plan_id}', headers=other).status_code == 404


def test_new_link_and_stop_sharing_turn_old_links_off() -> None:
    owner, _ = session('tourist', 'Careful Sharer')
    plan_id = new_plan(owner)['id']
    first = client.put(f'{PLANS}/{plan_id}/share', headers=owner).json()['share_token']
    second = client.post(f'{PLANS}/{plan_id}/share/new', headers=owner).json()['share_token']
    assert second != first
    assert shared(first).status_code == 404
    assert shared(second).status_code == 200

    off = client.delete(f'{PLANS}/{plan_id}/share', headers=owner)
    assert off.status_code == 200 and off.json()['share_token'] is None
    gone = shared(second)
    assert gone.status_code == 404
    assert 'turned off' in gone.json()['detail']

    # Turning it on again makes a fresh link; the old one stays dead.
    third = client.put(f'{PLANS}/{plan_id}/share', headers=owner).json()['share_token']
    assert third not in (first, second)
    assert shared(second).status_code == 404


def test_bad_tokens_and_deleted_plans() -> None:
    for token in ('short', 'x' * 65, 'not a token!!' * 3):
        assert shared(token).status_code == 404
    owner, _ = session('tourist', 'Deletes Plans')
    plan_id = new_plan(owner)['id']
    token = client.put(f'{PLANS}/{plan_id}/share', headers=owner).json()['share_token']
    assert client.delete(f'{PLANS}/{plan_id}', headers=owner).status_code == 204
    assert shared(token).status_code == 404


def test_editing_after_sharing_shows_on_the_link() -> None:
    owner, _ = session('tourist', 'Live Editor')
    plan_id = new_plan(owner)['id']
    token = client.put(f'{PLANS}/{plan_id}/share', headers=owner).json()['share_token']
    client.patch(f'{PLANS}/{plan_id}', json={'title': 'Renamed trip'}, headers=owner)
    assert shared(token).json()['title'] == 'Renamed trip'
