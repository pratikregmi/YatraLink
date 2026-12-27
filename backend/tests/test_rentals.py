from datetime import date, timedelta

from app.adapters.mail.mailer import MemoryMailer
from app.adapters.persistence.database import SessionLocal
from app.domain.models import RentalStatus, User, VehicleReservation
from app.features.rentals.wiring import build_rental_service
from tests.test_admin_and_guides import admin_headers, client, onboard, session

TODAY = date.today()


def vehicle_payload(**overrides) -> dict:
    payload = {
        'kind': 'scooter',
        'title': 'Honda Dio 110',
        'description': 'Two helmets included.',
        'seats': 2,
        'transmission': 'automatic',
        'with_driver': False,
        'daily_rate': '1500.00',
        'destination_slug': 'pokhara',
        'pickup_area': 'Lakeside, near Barahi Chowk',
    }
    payload.update(overrides)
    return payload


def subjects_to(address: str) -> list[str]:
    return [message.subject for message in MemoryMailer.outbox if message.recipient == address]


def owner_with_vehicle(approve: bool = True, **vehicle) -> tuple[dict, dict, dict]:
    headers, email = session('guide', 'Rental Owner')
    provider = onboard(headers)
    if approve:
        response = client.patch(f"/api/v1/admin/providers/{provider['id']}/review", json={'status': 'approved'}, headers=admin_headers())
        assert response.status_code == 200, response.text
    added = client.post('/api/v1/rentals/my-vehicles', json=vehicle_payload(**vehicle), headers=headers)
    assert added.status_code == 201, added.text
    return headers, provider, {**added.json(), 'owner_email': email}


def reserve(headers, vehicle_id: int, start: int = 3, days: int = 2, **extra):
    first = TODAY + timedelta(days=start)
    return client.post(
        '/api/v1/rentals/reservations',
        json={'vehicle_id': vehicle_id, 'first_day': first.isoformat(), 'last_day': (first + timedelta(days=days - 1)).isoformat(), **extra},
        headers=headers,
    )


def test_listing_starts_empty_and_shows_only_approved_owners() -> None:
    assert client.get('/api/v1/rentals/vehicles', params={'destination': 'lumbini'}).json() == []
    _, _, hidden = owner_with_vehicle(approve=False, destination_slug='lumbini')
    assert client.get('/api/v1/rentals/vehicles', params={'destination': 'lumbini'}).json() == []
    assert client.get(f"/api/v1/rentals/vehicles/{hidden['id']}").status_code == 404

    _, provider, shown = owner_with_vehicle(destination_slug='lumbini', kind='car', seats=4, with_driver=True, title='Toyota Corolla')
    listed = client.get('/api/v1/rentals/vehicles', params={'destination': 'lumbini'}).json()
    assert [item['id'] for item in listed] == [shown['id']]
    item = listed[0]
    assert item['owner']['provider_id'] == provider['id']
    assert item['trust_level'] == 'unverified'  # no approved verification records yet
    assert item['currency'] == 'NPR' and item['destination']['name'] == 'Lumbini'
    assert client.get('/api/v1/rentals/vehicles', params={'destination': 'lumbini', 'kind': 'scooter'}).json() == []


def test_vehicle_validation() -> None:
    headers, _ = session('guide', 'Vehicle Rules')
    onboard(headers)
    cases = [
        (vehicle_payload(seats=3), 'seats'),
        (vehicle_payload(with_driver=True), 'without a driver'),
        (vehicle_payload(destination_slug='atlantis'), 'Unknown destination'),
    ]
    for payload, message in cases:
        response = client.post('/api/v1/rentals/my-vehicles', json=payload, headers=headers)
        assert response.status_code == 400 and message in response.json()['detail'], response.text
    assert client.post('/api/v1/rentals/my-vehicles', json=vehicle_payload(daily_rate='0'), headers=headers).status_code == 422
    tourist, _ = session('tourist', 'Not An Owner')
    assert client.post('/api/v1/rentals/my-vehicles', json=vehicle_payload(), headers=tourist).status_code == 403


def test_reservation_lifecycle_prices_days_and_emails() -> None:
    owner, _, vehicle = owner_with_vehicle()
    tourist, tourist_email = session('tourist', 'Rental Traveler')
    created = reserve(tourist, vehicle['id'], days=3, notes='Arriving by bus')
    assert created.status_code == 201, created.text
    reservation = created.json()
    assert reservation['status'] == 'requested' and reservation['days'] == 3
    assert reservation['price_snapshot'] == '4500.00'
    assert 'Rental request for your Honda Dio 110' in subjects_to(vehicle['owner_email'])

    owner_view = client.get('/api/v1/rentals/reservations', headers=owner).json()
    assert [item['id'] for item in owner_view] == [reservation['id']]
    assert owner_view[0]['tourist_name'] == 'Rental Traveler'

    url = f"/api/v1/rentals/reservations/{reservation['id']}/status"
    assert client.patch(url, json={'status': 'accepted'}, headers=tourist).status_code == 403
    accepted = client.patch(url, json={'status': 'accepted'}, headers=owner)
    assert accepted.status_code == 200 and accepted.json()['status'] == 'accepted'
    assert client.patch(url, json={'status': 'completed'}, headers=owner).status_code == 409  # not over yet
    assert 'Your rental is confirmed · YatraOne' in subjects_to(tourist_email)

    # The accepted days are now taken.
    clash = reserve(tourist, vehicle['id'], start=4, days=1)
    assert clash.status_code == 409
    assert reserve(tourist, vehicle['id'], start=10, days=1).status_code == 201

    cancelled = client.patch(url, json={'status': 'cancelled'}, headers=tourist)
    assert cancelled.status_code == 200 and cancelled.json()['status'] == 'cancelled'
    assert client.patch(url, json={'status': 'accepted'}, headers=owner).status_code == 409
    assert 'Rental Traveler cancelled a rental' in subjects_to(vehicle['owner_email'])
    assert len(client.get('/api/v1/rentals/reservations', headers=tourist).json()) == 2


def test_reservation_rules() -> None:
    owner, _, vehicle = owner_with_vehicle()
    tourist, _ = session('tourist', 'Rule Tester')
    assert reserve(owner, vehicle['id']).status_code == 403  # guides cannot reserve
    # A day of slack for travelers west of the server; earlier is refused.
    assert reserve(tourist, vehicle['id'], start=-2).status_code == 400
    assert reserve(tourist, vehicle['id'], start=800).status_code == 400
    assert reserve(tourist, vehicle['id'], days=61).status_code == 400
    assert reserve(tourist, 999999).status_code == 404
    first = TODAY + timedelta(days=5)
    backwards = client.post(
        '/api/v1/rentals/reservations',
        json={'vehicle_id': vehicle['id'], 'first_day': first.isoformat(), 'last_day': (first - timedelta(days=1)).isoformat()},
        headers=tourist,
    )
    assert backwards.status_code == 400
    stranger, _ = session('tourist', 'Stranger')
    made = reserve(tourist, vehicle['id']).json()
    assert client.patch(f"/api/v1/rentals/reservations/{made['id']}/status", json={'status': 'cancelled'}, headers=stranger).status_code == 404

    # Hiding the vehicle removes it from the public list and blocks new requests.
    hidden = client.put(f"/api/v1/rentals/my-vehicles/{vehicle['id']}", json=vehicle_payload(is_active=False), headers=owner)
    assert hidden.status_code == 200 and hidden.json()['is_active'] is False
    assert reserve(tourist, vehicle['id']).status_code == 404
    assert vehicle['id'] not in {item['id'] for item in client.get('/api/v1/rentals/vehicles').json()}


def test_completing_after_the_last_day() -> None:
    owner, _, vehicle = owner_with_vehicle()
    tourist, _ = session('tourist', 'Past Rental')
    made = reserve(tourist, vehicle['id'], start=1, days=1).json()
    url = f"/api/v1/rentals/reservations/{made['id']}/status"
    assert client.patch(url, json={'status': 'accepted'}, headers=owner).status_code == 200
    db = SessionLocal()
    try:
        owner_user = db.get(VehicleReservation, made['id']).vehicle.provider.user
        later = build_rental_service(db, today=lambda: TODAY + timedelta(days=5))
        done = later.change_status(actor=owner_user, reservation_id=made['id'], status=RentalStatus.COMPLETED)
        assert done.status == RentalStatus.COMPLETED
        assert isinstance(owner_user, User)
    finally:
        db.close()
