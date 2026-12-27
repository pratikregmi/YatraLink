"""Local experiences: guides list them, an admin approves each one, travelers request places."""

from datetime import date, timedelta

from app.adapters.mail.mailer import MemoryMailer
from app.adapters.persistence.database import SessionLocal
from app.domain.models import ExperienceBooking, ExperienceBookingStatus
from app.features.experiences.wiring import build_experience_service
from app.domain.models import User
from tests.test_admin_and_guides import admin_headers, client, onboard, session

API = '/api/v1'
TODAY = date.today()


def next_weekday(weekday: int, after: int = 2) -> date:
    """The first given weekday at least `after` days from today."""
    day = TODAY + timedelta(days=after)
    while day.weekday() != weekday:
        day += timedelta(days=1)
    return day


def payload(**overrides) -> dict:
    data = {
        'category': 'cooking',
        'title': 'Momo making in a family kitchen',
        'summary': 'Fold and steam momos with a Newar family, then eat them together.',
        'description': (
            'We shop for vegetables at the morning market, make the dough and filling together, '
            'learn three ways to fold momos and finish with a shared meal and achar.'
        ),
        'destination_slug': 'kathmandu',
        'meeting_point': 'Asan Tole, by the Annapurna temple',
        'duration_minutes': 180,
        'price_per_person': '2500.00',
        'max_group': 4,
        'weekdays': [0, 2, 4],
        'start_time': '10:00',
        'includes': 'Ingredients, apron, lunch',
    }
    data.update(overrides)
    return data


def subjects_to(address: str) -> list[str]:
    return [message.subject for message in MemoryMailer.outbox if message.recipient == address]


def guide(approve_profile: bool = True) -> tuple[dict, dict, str]:
    headers, email = session('guide', 'Experience Guide')
    provider = onboard(headers)
    if approve_profile:
        response = client.patch(f"{API}/admin/providers/{provider['id']}/review", json={'status': 'approved'}, headers=admin_headers())
        assert response.status_code == 200, response.text
    return headers, provider, email


def review(experience_id: int, decision: str = 'approve', note: str | None = None, headers=None):
    return client.post(
        f'{API}/admin/experiences/{experience_id}/review', json={'decision': decision, 'note': note}, headers=headers or admin_headers(),
    )


def live_experience(**overrides) -> tuple[dict, dict, str]:
    headers, _, email = guide()
    created = client.post(f'{API}/experiences/mine', json=payload(**overrides), headers=headers)
    assert created.status_code == 201, created.text
    assert review(created.json()['id']).status_code == 200
    return headers, created.json(), email


def book(headers, experience_id: int, day: date, people: int = 2, **extra):
    return client.post(
        f'{API}/experiences/bookings',
        json={'experience_id': experience_id, 'day': day.isoformat(), 'people': people, **extra},
        headers=headers,
    )


def test_new_listing_waits_for_admin_and_starts_hidden() -> None:
    assert client.get(f'{API}/experiences', params={'destination': 'bandipur'}).json() == []
    headers, _, email = guide()
    created = client.post(f'{API}/experiences/mine', json=payload(destination_slug='bandipur'), headers=headers)
    assert created.status_code == 201, created.text
    item = created.json()
    assert item['status'] == 'pending'
    assert item['is_public'] is False
    assert item['weekdays'] == [0, 2, 4]
    assert item['category_label'] == 'Cooking and food'
    assert client.get(f'{API}/experiences', params={'destination': 'bandipur'}).json() == []
    assert client.get(f"{API}/experiences/{item['id']}").status_code == 404

    admin = admin_headers()
    queue = client.get(f'{API}/admin/experiences/review', headers=admin).json()
    assert item['id'] in [entry['id'] for entry in queue]
    MemoryMailer.outbox.clear()
    approved = review(item['id'], headers=admin)
    assert approved.status_code == 200, approved.text
    assert approved.json()['status'] == 'approved'
    assert subjects_to(email) == ['Your experience is approved · YatraOne']

    listed = client.get(f'{API}/experiences', params={'destination': 'bandipur'}).json()
    assert [entry['id'] for entry in listed] == [item['id']]
    assert listed[0]['guide']['languages'] == ['English', 'Japanese']
    assert listed[0]['trust_level'] in {'unverified', 'id_verified', 'licensed', 'trusted'}
    assert review(item['id'], headers=admin).status_code == 409


def test_listing_of_an_unapproved_guide_stays_hidden_even_when_approved() -> None:
    headers, _, _ = guide(approve_profile=False)
    created = client.post(f'{API}/experiences/mine', json=payload(destination_slug='lumbini'), headers=headers).json()
    assert review(created['id']).status_code == 200
    assert client.get(f"{API}/experiences/{created['id']}").status_code == 404
    mine = client.get(f'{API}/experiences/mine', headers=headers).json()
    assert mine[0]['status'] == 'approved' and mine[0]['is_public'] is False


def test_send_back_needs_a_note_and_edits_go_back_for_review() -> None:
    headers, _, email = guide()
    item = client.post(f'{API}/experiences/mine', json=payload(), headers=headers).json()
    assert review(item['id'], 'reject').status_code == 422
    MemoryMailer.outbox.clear()
    sent_back = review(item['id'], 'reject', 'Please add what travelers should bring.')
    assert sent_back.status_code == 200 and sent_back.json()['status'] == 'rejected'
    assert subjects_to(email) == ['Your experience needs a few changes · YatraOne']
    mine = client.get(f'{API}/experiences/mine', headers=headers).json()[0]
    assert mine['review_note'] == 'Please add what travelers should bring.'

    edited = client.put(f"{API}/experiences/mine/{item['id']}", json=payload(includes='Bring comfortable shoes'), headers=headers)
    assert edited.status_code == 200 and edited.json()['status'] == 'pending' and edited.json()['review_note'] is None
    assert review(item['id']).status_code == 200

    # Editing a live listing takes it off the public list until it is approved again.
    client.put(f"{API}/experiences/mine/{item['id']}", json=payload(price_per_person='2800.00'), headers=headers)
    assert client.get(f"{API}/experiences/{item['id']}").status_code == 404
    assert review(item['id']).status_code == 200
    assert client.get(f"{API}/experiences/{item['id']}").json()['price_per_person'] == '2800.00'


def test_listing_rules() -> None:
    headers, _, _ = guide()
    bad = [
        payload(weekdays=[]),
        payload(weekdays=[7]),
        payload(duration_minutes=10),
        payload(max_group=0),
        payload(price_per_person='0'),
        payload(start_time='25:00'),
        payload(description='Too short.'),
    ]
    for body in bad:
        assert client.post(f'{API}/experiences/mine', json=body, headers=headers).status_code == 422, body
    assert client.post(f'{API}/experiences/mine', json=payload(destination_slug='atlantis'), headers=headers).status_code == 400

    tourist, _ = session('tourist', 'Not A Guide')
    assert client.post(f'{API}/experiences/mine', json=payload(), headers=tourist).status_code == 403
    assert client.get(f'{API}/admin/experiences', headers=tourist).status_code == 403
    item = client.post(f'{API}/experiences/mine', json=payload(), headers=headers).json()
    assert review(item['id'], headers=tourist).status_code == 403
    other, _, _ = guide()
    assert client.put(f"{API}/experiences/mine/{item['id']}", json=payload(), headers=other).status_code == 404


def test_pausing_and_admin_hiding() -> None:
    headers, item, _ = live_experience(destination_slug='nagarkot')
    paused = client.patch(f"{API}/experiences/mine/{item['id']}/active", json={'is_active': False}, headers=headers)
    assert paused.status_code == 200 and paused.json()['status'] == 'approved'
    assert client.get(f"{API}/experiences/{item['id']}").status_code == 404
    client.patch(f"{API}/experiences/mine/{item['id']}/active", json={'is_active': True}, headers=headers)
    assert client.get(f"{API}/experiences/{item['id']}").status_code == 200

    admin = admin_headers()
    hidden = client.patch(f"{API}/admin/experiences/{item['id']}/visibility", json={'hidden': True}, headers=admin)
    assert hidden.status_code == 200 and hidden.json()['hidden_by_admin'] is True
    assert client.get(f"{API}/experiences/{item['id']}").status_code == 404
    client.patch(f"{API}/admin/experiences/{item['id']}/visibility", json={'hidden': False}, headers=admin)
    assert client.get(f"{API}/experiences/{item['id']}").status_code == 200


def test_booking_flow_and_group_size() -> None:
    guide_headers, item, guide_email = live_experience(max_group=4)
    monday = next_weekday(0)
    tuesday = monday + timedelta(days=1)

    places = client.get(f"{API}/experiences/{item['id']}/places", params={'day': monday.isoformat()}).json()
    assert places == {'day': monday.isoformat(), 'runs': True, 'places_left': 4}
    assert client.get(f"{API}/experiences/{item['id']}/places", params={'day': tuesday.isoformat()}).json()['runs'] is False

    asha, asha_email = session('tourist', 'Asha Traveler')
    assert book(asha, item['id'], tuesday).status_code == 400
    assert book(asha, item['id'], monday, people=5).status_code == 400
    assert book(asha, item['id'], TODAY - timedelta(days=3)).status_code == 400

    MemoryMailer.outbox.clear()
    first = book(asha, item['id'], monday, people=3, notes='Vegetarian please')
    assert first.status_code == 201, first.text
    assert first.json()['price_snapshot'] == '7500.00'
    assert first.json()['status'] == 'requested'
    assert subjects_to(guide_email) == [f"Request for {item['title']}"]
    assert book(asha, item['id'], monday).status_code == 409

    accepted = client.patch(f"{API}/experiences/bookings/{first.json()['id']}/status", json={'status': 'accepted'}, headers=guide_headers)
    assert accepted.status_code == 200, accepted.text
    assert subjects_to(asha_email) == ['Your experience is confirmed · YatraOne']
    assert client.get(f"{API}/experiences/{item['id']}/places", params={'day': monday.isoformat()}).json()['places_left'] == 1

    ravi, _ = session('tourist', 'Ravi Traveler')
    too_many = book(ravi, item['id'], monday, people=2)
    assert too_many.status_code == 409 and 'Only 1 place is left' in too_many.json()['detail']
    one = book(ravi, item['id'], monday, people=1)
    assert one.status_code == 201

    # A request that no longer fits can't be accepted.
    mina, _ = session('tourist', 'Mina Traveler')
    waiting = book(mina, item['id'], monday, people=1).json()
    assert client.patch(f"{API}/experiences/bookings/{one.json()['id']}/status", json={'status': 'accepted'}, headers=guide_headers).status_code == 200
    full = client.patch(f"{API}/experiences/bookings/{waiting['id']}/status", json={'status': 'accepted'}, headers=guide_headers)
    assert full.status_code == 409
    assert book(session('tourist', 'Late Traveler')[0], item['id'], monday, people=1).json()['detail'] == 'This day is full. Try another day.'

    # Travelers can't accept their own request; guides see theirs; travelers see only their own.
    assert client.patch(f"{API}/experiences/bookings/{waiting['id']}/status", json={'status': 'accepted'}, headers=mina).status_code == 403
    assert {entry['id'] for entry in client.get(f'{API}/experiences/bookings', headers=asha).json()} == {first.json()['id']}
    assert first.json()['id'] in {entry['id'] for entry in client.get(f'{API}/experiences/bookings', headers=guide_headers).json()}

    # Cancelling frees the places.
    cancelled = client.patch(f"{API}/experiences/bookings/{first.json()['id']}/status", json={'status': 'cancelled'}, headers=asha)
    assert cancelled.status_code == 200
    assert client.get(f"{API}/experiences/{item['id']}/places", params={'day': monday.isoformat()}).json()['places_left'] == 3
    assert client.patch(f"{API}/experiences/bookings/{first.json()['id']}/status", json={'status': 'accepted'}, headers=guide_headers).status_code == 409


def test_only_travelers_book_and_not_their_own() -> None:
    guide_headers, item, _ = live_experience()
    monday = next_weekday(0)
    assert book(guide_headers, item['id'], monday).status_code == 403
    assert book(admin_headers(), item['id'], monday).status_code == 403


def test_completed_only_after_the_day() -> None:
    guide_headers, item, _ = live_experience()
    monday = next_weekday(0)
    tourist, _ = session('tourist', 'Done Traveler')
    booking = book(tourist, item['id'], monday, people=1).json()
    client.patch(f"{API}/experiences/bookings/{booking['id']}/status", json={'status': 'accepted'}, headers=guide_headers)
    assert client.patch(f"{API}/experiences/bookings/{booking['id']}/status", json={'status': 'completed'}, headers=guide_headers).status_code == 409

    db = SessionLocal()
    try:
        owner = db.query(User).filter(User.id == client.get(f'{API}/auth/me', headers=guide_headers).json()['id']).one()
        later = build_experience_service(db, today=lambda: monday + timedelta(days=1))
        done = later.change_status(actor=owner, booking_id=booking['id'], status=ExperienceBookingStatus.COMPLETED)
        assert done.status == ExperienceBookingStatus.COMPLETED
        assert db.get(ExperienceBooking, booking['id']).status == ExperienceBookingStatus.COMPLETED
    finally:
        db.close()
