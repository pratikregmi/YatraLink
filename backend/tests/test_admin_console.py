from tests.test_admin_and_guides import admin_headers, client, session
from tests.test_engagement import comment, published_story
from tests.test_rentals import owner_with_vehicle, reserve, vehicle_payload


def audit_actions() -> list[dict]:
    response = client.get('/api/v1/admin/audit-logs', headers=admin_headers())
    assert response.status_code == 200
    return response.json()


def test_admin_endpoints_are_admin_only() -> None:
    tourist, _ = session('tourist', 'Not Staff')
    for path in ('/api/v1/admin/rentals/vehicles', '/api/v1/admin/stories/comments'):
        assert client.get(path).status_code == 401
        assert client.get(path, headers=tourist).status_code == 403
    assert client.patch('/api/v1/admin/rentals/vehicles/1/visibility', json={'hidden': True}, headers=tourist).status_code == 403


def test_overview_counts_rentals_and_story_engagement() -> None:
    admin = admin_headers()
    before = client.get('/api/v1/admin/overview', headers=admin).json()
    _, _, vehicle = owner_with_vehicle(destination_slug='chitwan')
    tourist, _ = session('tourist', 'Counting Traveller')
    assert reserve(tourist, vehicle['id']).status_code == 201
    _, post = published_story()
    client.put(f"/api/v1/blogs/posts/{post['slug']}/like", headers=tourist)
    comment(post['slug'], tourist, 'Counted once')

    after = client.get('/api/v1/admin/overview', headers=admin).json()
    assert after['vehicles_total'] == before['vehicles_total'] + 1
    assert after['vehicles_listed'] == before['vehicles_listed'] + 1
    assert after['rentals_by_status'].get('requested', 0) == before['rentals_by_status'].get('requested', 0) + 1
    assert after['story_likes'] == before['story_likes'] + 1
    assert after['story_comments'] == before['story_comments'] + 1


def test_admin_can_hide_a_vehicle_and_the_owner_cannot_undo_it() -> None:
    owner, _, vehicle = owner_with_vehicle(destination_slug='bandipur', title='Royal Enfield Classic', kind='motorbike', seats=2)
    admin = admin_headers()
    listed = client.get('/api/v1/admin/rentals/vehicles', headers=admin).json()
    row = next(item for item in listed if item['id'] == vehicle['id'])
    assert row['owner_status'] == 'approved' and row['hidden_by_admin'] is False and row['owner_email'] == vehicle['owner_email']

    hidden = client.patch(f"/api/v1/admin/rentals/vehicles/{vehicle['id']}/visibility", json={'hidden': True}, headers=admin)
    assert hidden.status_code == 200 and hidden.json()['hidden_by_admin'] is True
    assert client.get(f"/api/v1/rentals/vehicles/{vehicle['id']}").status_code == 404
    assert vehicle['id'] not in [item['id'] for item in client.get('/api/v1/rentals/vehicles', params={'destination': 'bandipur'}).json()]

    mine = client.get('/api/v1/rentals/my-vehicles', headers=owner).json()
    assert next(item for item in mine if item['id'] == vehicle['id'])['hidden_by_admin'] is True
    update = client.put(
        f"/api/v1/rentals/my-vehicles/{vehicle['id']}",
        json={**vehicle_payload(destination_slug='bandipur', title='Royal Enfield Classic', kind='motorbike', seats=2), 'is_active': True},
        headers=owner,
    )
    assert update.status_code == 200
    assert client.get(f"/api/v1/rentals/vehicles/{vehicle['id']}").status_code == 404

    log = audit_actions()[0]
    assert log['action'] == 'vehicle.hidden' and log['actor_name'] and log['target_name'] == 'Rental Owner'

    client.patch(f"/api/v1/admin/rentals/vehicles/{vehicle['id']}/visibility", json={'hidden': False}, headers=admin)
    assert client.get(f"/api/v1/rentals/vehicles/{vehicle['id']}").status_code == 200
    assert audit_actions()[0]['action'] == 'vehicle.shown'


def test_admin_cancelling_a_rental_is_recorded() -> None:
    _, _, vehicle = owner_with_vehicle(destination_slug='pokhara')
    tourist, _ = session('tourist', 'Cancelled Traveller')
    reservation = reserve(tourist, vehicle['id'], start=20).json()
    admin = admin_headers()
    assert reservation['id'] in [item['id'] for item in client.get('/api/v1/rentals/reservations', headers=admin).json()]
    cancelled = client.patch(f"/api/v1/rentals/reservations/{reservation['id']}/status", json={'status': 'cancelled'}, headers=admin)
    assert cancelled.status_code == 200
    log = audit_actions()[0]
    assert log['action'] == 'rental.status_changed' and log['target_name'] == 'Cancelled Traveller'


def test_admin_comment_moderation() -> None:
    _, post = published_story('Moderated Story')
    reader, _ = session('tourist', 'Loud Reader')
    created = comment(post['slug'], reader, 'Buy cheap followers here').json()['comments'][-1]
    admin = admin_headers()

    recent = client.get('/api/v1/admin/stories/comments', headers=admin).json()
    row = next(item for item in recent if item['id'] == created['id'])
    assert row['story_slug'] == post['slug'] and row['author_name'] == 'Loud Reader' and row['removed'] is False

    assert client.delete(f"/api/v1/blogs/comments/{created['id']}", headers=admin).status_code == 204
    removed = client.get('/api/v1/admin/stories/comments', params={'removed': True}, headers=admin).json()
    assert created['id'] in [item['id'] for item in removed]
    assert created['id'] not in [item['id'] for item in client.get('/api/v1/admin/stories/comments', params={'removed': False}, headers=admin).json()]
    log = audit_actions()[0]
    assert log['action'] == 'comment.removed' and log['target_name'] == 'Loud Reader'
