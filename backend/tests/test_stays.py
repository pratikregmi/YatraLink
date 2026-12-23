import re

from fastapi.testclient import TestClient

from app.features.explore.catalog import DESTINATIONS, DESTINATIONS_BY_SLUG
from app.features.explore.routes import TREK_ROUTES
from app.features.stays.catalog import KIND_LABELS, STAY_AREAS, STAYS
from app.main import app

client = TestClient(app)
PLACE_SLUGS = {place.slug for destination in DESTINATIONS for place in destination.places}
# Words that would read as an unsourced quality claim or market data.
CLAIM_WORDS = re.compile(r'\b(best|top-rated|cheapest|award-winning|\d+\s*star|rs\.?\s*\d|\$\s*\d|usd|npr)\b', re.IGNORECASE)


def test_every_stay_is_sourced_and_references_real_catalog_entries():
    assert len({stay.slug for stay in STAYS}) == len(STAYS)
    for stay in STAYS:
        assert stay.destination in DESTINATIONS_BY_SLUG, stay.slug
        assert stay.kind in KIND_LABELS, stay.slug
        assert stay.sources, f'{stay.slug} needs at least one public source'
        assert all(source.url.startswith(('https://', 'http://')) for source in stay.sources), stay.slug
        assert not stay.place_slug or stay.place_slug in PLACE_SLUGS, stay.slug
        assert not CLAIM_WORDS.search(stay.description), stay.slug
        if stay.location:
            lat, lng = stay.location
            assert 26.3 <= lat <= 30.5 and 80.0 <= lng <= 88.3, stay.slug
        for recognition in stay.recognitions:
            assert recognition.sources, f'{stay.slug}: a recognition must link to where it was published'
            assert all(len(source.date) == 10 for source in recognition.sources)
    for area in STAY_AREAS:
        assert area.destination in DESTINATIONS_BY_SLUG
        assert not area.place_slug or area.place_slug in PLACE_SLUGS, area.name


def test_every_destination_has_somewhere_to_stay():
    covered = {stay.destination for stay in STAYS} | {area.destination for area in STAY_AREAS}
    assert covered == set(DESTINATIONS_BY_SLUG)


def test_stay_guide_for_a_destination_lists_its_stays_and_areas_with_the_notice():
    body = client.get('/api/v1/stays', params={'destination': 'pokhara'}).json()
    assert 'do not take bookings' in body['notice']
    assert body['stays'] and all(stay['destination']['slug'] == 'pokhara' for stay in body['stays'])
    assert {'Lakeside', 'Sarangkot'} <= {area['name'] for area in body['areas']}
    for stay in body['stays']:
        assert stay['maps_query'].endswith(', Nepal')
        assert stay['sources']
    assert sum(kind['count'] for kind in body['kinds']) == len(body['stays'])


def test_stay_search_by_destination_name_hotel_name_or_trek_place():
    pokhara = client.get('/api/v1/stays', params={'q': 'Pokhara'}).json()
    assert pokhara['stays'] and {stay['destination']['slug'] for stay in pokhara['stays']} == {'pokhara'}
    assert pokhara['areas']

    fish_tail = client.get('/api/v1/stays', params={'q': 'fish tail'}).json()['stays']
    assert [stay['slug'] for stay in fish_tail] == ['fish-tail-lodge']

    tilicho = client.get('/api/v1/stays', params={'q': 'tilicho'}).json()
    assert {stay['destination']['slug'] for stay in tilicho['stays']} == {'manang'}

    assert client.get('/api/v1/stays', params={'q': 'zzzz-nowhere'}).json()['stays'] == []


def test_kind_filter_and_recognised_stays_come_first():
    lodges = client.get('/api/v1/stays', params={'kind': 'trek_lodge'}).json()['stays']
    assert lodges and all(stay['kind'] == 'trek_lodge' for stay in lodges)

    manang = client.get('/api/v1/stays', params={'destination': 'manang'}).json()['stays']
    assert manang[0]['slug'] == 'mln-manang'
    recognition = manang[0]['recognitions'][0]
    assert 'TIME' in recognition['title'] and recognition['year'] == 2026
    assert any(source['url'].startswith('https://time.com/') for source in recognition['sources'])

    mustang = client.get('/api/v1/stays', params={'destination': 'mustang'}).json()['stays']
    assert mustang[0]['slug'] == 'shinta-mani-mustang'
    assert 'Robb Report' in mustang[0]['recognitions'][0]['title']

    # No stay carries a recognition unless the catalog gives it one with sources.
    everything = client.get('/api/v1/stays').json()['stays']
    assert {stay['slug'] for stay in everything if stay['recognitions']} == {'mln-manang', 'shinta-mani-mustang'}


def test_destination_pages_include_trek_routes_and_stay_counts():
    manang = client.get('/api/v1/explore/destinations/manang').json()
    assert manang['stay_count'] == sum(1 for stay in STAYS if stay.destination == 'manang')
    route = manang['routes'][0]
    names = [stage['name'] for stage in route['stages']]
    assert names.index('Manang village') < names.index('Tilicho Lake') < names.index('Thorong La')
    thorong = next(stage for stage in route['stages'] if stage['name'] == 'Thorong La')
    assert thorong['altitude_m'] == 5416 and not thorong['sleep']
    assert next(stage for stage in route['stages'] if stage['name'] == 'Tilicho Lake')['side_trip']
    for note in route['notes']:
        for source in note['sources']:
            assert source['url'].startswith('https://')

    assert client.get('/api/v1/explore/destinations/mustang').json()['routes'][0]['slug'] == route['slug']
    assert client.get('/api/v1/explore/destinations/kathmandu').json()['routes'] == []

    summaries = {item['slug']: item for item in client.get('/api/v1/explore/destinations').json()}
    assert summaries['pokhara']['stay_count'] > 0


def test_trek_route_stages_reference_real_places():
    for route in TREK_ROUTES:
        assert set(route.destinations) <= set(DESTINATIONS_BY_SLUG)
        for stage in route.stages:
            assert not stage.place_slug or stage.place_slug in PLACE_SLUGS, stage.name
            assert not stage.destination or stage.destination in route.destinations, stage.name
            if stage.altitude_m is not None:
                assert 500 < stage.altitude_m < 6000, stage.name


def test_new_trekking_destinations_are_searchable():
    for query, slug in (('tilicho', 'manang'), ('thorong la', 'manang'), ('lo manthang', 'mustang'), ('muktinath', 'mustang')):
        results = client.get('/api/v1/explore/destinations', params={'q': query}).json()
        assert results[0]['slug'] == slug, query
