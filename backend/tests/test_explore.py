from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient

from app.adapters.persistence.database import SessionLocal
from app.adapters.security.password_hasher import hash_password
from app.main import app
from app.domain.models import (
    Booking,
    BookingStatus,
    Provider,
    ProviderCategory,
    ProviderServiceArea,
    ProviderStatus,
    Review,
    User,
    UserRole,
)

client = TestClient(app)


def _user(db, name: str, role: UserRole) -> User:
    record = User(
        full_name=name,
        email=f'explore-{uuid4().hex[:10]}@example.com',
        password_hash=hash_password('StrongPass123!'),
        role=role,
        is_active=True,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def _guide(db, name: str, *, languages: str, destinations: list[str], status=ProviderStatus.APPROVED) -> Provider:
    owner = _user(db, name, UserRole.LOCAL_GUIDE)
    provider = Provider(
        user_id=owner.id,
        category=ProviderCategory.GUIDE,
        bio='A guide profile that is long enough to pass.',
        years_experience=7,
        daily_rate=Decimal('50.00'),
        languages=languages,
        status=status,
        service_areas=[ProviderServiceArea(destination_slug=slug) for slug in destinations],
    )
    db.add(provider)
    db.commit()
    db.refresh(provider)
    return provider


def test_destination_search_finds_city_from_a_place_name() -> None:
    response = client.get('/api/v1/explore/destinations', params={'q': 'patan durbar square'})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body[0]['slug'] == 'patan'
    assert body[0]['matched_places'][0]['slug'] == 'patan-durbar-square'


def test_destination_search_by_alias_and_listing() -> None:
    everything = client.get('/api/v1/explore/destinations').json()
    assert {'kathmandu', 'patan', 'bhaktapur', 'pokhara'} <= {item['slug'] for item in everything}

    monkey = client.get('/api/v1/explore/destinations', params={'q': 'monkey temple'}).json()
    assert monkey[0]['slug'] == 'kathmandu'

    assert client.get('/api/v1/explore/destinations', params={'q': 'zzzz-nowhere'}).json() == []


def test_destination_detail_and_unknown_slug() -> None:
    detail = client.get('/api/v1/explore/destinations/bhaktapur')
    assert detail.status_code == 200, detail.text
    assert any(place['slug'] == 'nyatapola-temple' for place in detail.json()['places'])

    assert client.get('/api/v1/explore/destinations/atlantis').status_code == 404


def test_languages_list_includes_common_traveler_languages() -> None:
    languages = client.get('/api/v1/explore/languages').json()
    assert {'English', 'Hindi', 'Russian', 'Japanese'} <= set(languages)


def test_discovery_filters_by_destination_and_exact_language_with_review_stats() -> None:
    db = SessionLocal()
    try:
        tag = uuid4().hex[:6]
        patan_hindi = _guide(db, f'Patan Hindi {tag}', languages='english,hindi', destinations=['patan'])
        patan_russian = _guide(db, f'Patan Russian {tag}', languages='russian', destinations=['patan', 'bhaktapur'])
        _guide(db, f'Pending Patan {tag}', languages='hindi', destinations=['patan'], status=ProviderStatus.PENDING)
        _guide(db, f'Pokhara Hindi {tag}', languages='hindi', destinations=['pokhara'])

        tourist = _user(db, f'Reviewer {tag}', UserRole.TOURIST)
        start = datetime.now(timezone.utc) - timedelta(days=5)
        booking = Booking(
            tourist_id=tourist.id,
            provider_id=patan_hindi.id,
            status=BookingStatus.COMPLETED,
            start_date=start,
            end_date=start + timedelta(days=1),
            price_snapshot=Decimal('50.00'),
        )
        db.add(booking)
        db.commit()
        db.add(Review(booking_id=booking.id, tourist_id=tourist.id, provider_id=patan_hindi.id, rating=4))
        db.commit()
        patan_hindi_id, patan_russian_id = patan_hindi.id, patan_russian.id
    finally:
        db.close()

    patan = client.get('/api/v1/providers', params={'destination': 'patan'}).json()
    patan_ids = {item['id'] for item in patan}
    assert {patan_hindi_id, patan_russian_id} <= patan_ids
    assert all('patan' in item['destinations'] for item in patan)

    hindi = client.get('/api/v1/providers', params={'destination': 'patan', 'language': 'Hindi'}).json()
    assert [item['id'] for item in hindi if item['full_name'].endswith(tag)] == [patan_hindi_id]
    match = next(item for item in hindi if item['id'] == patan_hindi_id)
    assert match['languages'] == ['English', 'Hindi']
    assert match['review_count'] == 1
    assert match['average_rating'] == 4.0
    assert match['trust_level'] == 'unverified'

    # A fragment of a language name must not match.
    assert client.get('/api/v1/providers', params={'language': 'ind'}).json() == []

    profile = client.get(f'/api/v1/providers/{patan_russian_id}').json()
    assert profile['destinations'] == ['patan', 'bhaktapur']
    assert profile['review_count'] == 0
    assert profile['average_rating'] is None


def test_booking_response_includes_guide_name_and_review_flag() -> None:
    from app.features.bookings.schemas import BookingResponse

    db = SessionLocal()
    try:
        guide = _guide(db, f'Booked Guide {uuid4().hex[:6]}', languages='english', destinations=['kathmandu'])
        tourist = _user(db, 'Booking Tourist', UserRole.TOURIST)
        start = datetime.now(timezone.utc) - timedelta(days=3)
        booking = Booking(
            tourist_id=tourist.id,
            provider_id=guide.id,
            status=BookingStatus.COMPLETED,
            start_date=start,
            end_date=start + timedelta(days=1),
            price_snapshot=Decimal('50.00'),
        )
        db.add(booking)
        db.commit()
        db.refresh(booking)

        before = BookingResponse.model_validate(booking)
        assert before.provider_name == guide.full_name
        assert before.provider_category == 'guide'
        assert before.has_review is False

        db.add(Review(booking_id=booking.id, tourist_id=tourist.id, provider_id=guide.id, rating=5))
        db.commit()
        db.refresh(booking)
        assert BookingResponse.model_validate(booking).has_review is True
    finally:
        db.close()


def test_every_destination_and_place_has_a_map_location_or_is_marked_as_spread_out():
    from app.features.explore.catalog import DESTINATIONS
    from app.features.explore.locations import DESTINATION_MAPS, PLACE_LOCATIONS, PLACES_WITHOUT_LOCATION

    place_slugs = {place.slug for destination in DESTINATIONS for place in destination.places}
    assert {destination.slug for destination in DESTINATIONS} == set(DESTINATION_MAPS)
    assert set(PLACE_LOCATIONS) | PLACES_WITHOUT_LOCATION == place_slugs
    assert not set(PLACE_LOCATIONS) & PLACES_WITHOUT_LOCATION
    # Every pin must fall inside Nepal's bounding box.
    pins = list(PLACE_LOCATIONS.values()) + [item.location for item in DESTINATION_MAPS.values()]
    for location in pins:
        assert 26.3 <= location.lat <= 30.5
        assert 80.0 <= location.lng <= 88.3


def test_destination_detail_includes_map_locations():
    response = client.get('/api/v1/explore/destinations/bhaktapur')
    assert response.status_code == 200
    body = response.json()
    assert body['location']['precision'] == 'area'
    assert body['map_zoom'] == 15
    places = {place['slug']: place for place in body['places']}
    assert places['nyatapola-temple']['location'] == {'lat': 27.6714, 'lng': 85.4293, 'precision': 'point'}

    chitwan = client.get('/api/v1/explore/destinations/chitwan').json()
    tharu = next(place for place in chitwan['places'] if place['slug'] == 'tharu-village')
    assert tharu['location'] is None


def test_map_search_text_names_the_place_and_stays_in_nepal():
    for slug in ('annapurna-region', 'everest-region', 'kathmandu', 'chitwan', 'lumbini'):
        body = client.get(f'/api/v1/explore/destinations/{slug}').json()
        assert body['maps_query'].endswith(', Nepal')
        for place in body['places']:
            assert place['maps_query'].endswith(', Nepal'), place

    annapurna = client.get('/api/v1/explore/destinations/annapurna-region').json()
    assert annapurna['maps_query'] == 'Annapurna, Gandaki Province, Nepal'
    poon_hill = next(place for place in annapurna['places'] if place['slug'] == 'poon-hill')
    assert poon_hill['maps_query'] == 'Poon Hill, Gandaki Province, Nepal'
    kathmandu = client.get('/api/v1/explore/destinations/kathmandu').json()
    assert kathmandu['maps_query'] == 'Kathmandu, Bagmati Province, Nepal'


def test_food_and_highlights_reference_real_catalog_entries() -> None:
    import json
    from pathlib import Path

    from app.features.explore.catalog import DESTINATIONS, DESTINATIONS_BY_SLUG
    from app.features.explore.food import CATEGORY_LABELS, DISHES
    from app.features.explore.highlights import HIGHLIGHTS

    credits = json.loads(
        (Path(__file__).resolve().parents[2] / 'frontend/src/features/explore/assets/photos/credits.json').read_text()
    )
    assert len({dish.slug for dish in DISHES}) == len(DISHES)
    for dish in DISHES:
        assert dish.category in CATEGORY_LABELS
        assert dish.destinations and set(dish.destinations) <= set(DESTINATIONS_BY_SLUG), dish.slug
        assert not dish.photo or dish.photo in credits, dish.photo

    from app.features.explore.food import DISHES_BY_SLUG, SIGNATURE_DISHES

    for destination_slug, signature in SIGNATURE_DISHES.items():
        for slug in signature:
            assert destination_slug in DISHES_BY_SLUG[slug].destinations, (destination_slug, slug)

    place_slugs = {place.slug for destination in DESTINATIONS for place in destination.places}
    assert set(HIGHLIGHTS) <= set(DESTINATIONS_BY_SLUG)
    for items in HIGHLIGHTS.values():
        for item in items:
            assert not item.place_slug or item.place_slug in place_slugs, item.place_slug


def test_food_guide_and_destination_food() -> None:
    body = client.get('/api/v1/explore/food').json()
    assert body['dishes'] and body['categories']
    momo = next(dish for dish in body['dishes'] if dish['slug'] == 'momo')
    assert momo['category_label'] == 'Street food'
    assert {'slug': 'kathmandu', 'name': 'Kathmandu'} in momo['destinations']

    newari = client.get('/api/v1/explore/food', params={'category': 'newari'}).json()['dishes']
    assert newari and all(dish['category'] == 'newari' for dish in newari)
    chitwan = client.get('/api/v1/explore/food', params={'destination': 'chitwan'}).json()['dishes']
    assert {'dhikri', 'ghonghi'} <= {dish['slug'] for dish in chitwan}

    bhaktapur = client.get('/api/v1/explore/destinations/bhaktapur').json()
    assert bhaktapur['dishes'][0]['slug'] == 'juju-dhau'  # signature dish first
    assert any(item['place_slug'] == 'pottery-square' for item in bhaktapur['highlights'])

    bandipur = client.get('/api/v1/explore/destinations/bandipur').json()
    assert {place['slug'] for place in bandipur['places']} >= {'bandipur-bazaar', 'siddha-cave'}
    assert all(place['location'] for place in bandipur['places'])
