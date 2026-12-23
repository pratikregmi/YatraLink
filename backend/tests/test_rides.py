from fastapi.testclient import TestClient

from app.features.explore.catalog import DESTINATIONS_BY_SLUG
from app.main import app


def test_ride_options_are_sourced_and_complete():
    response = TestClient(app).get('/api/v1/rides/options')
    assert response.status_code == 200
    body = response.json()

    assert {rate['mode'] for rate in body['rates']} == {'bike', 'car'}
    for rate in body['rates']:
        assert rate['per_km'] > 0
        assert rate['basis'] in {'average', 'cap'}
        assert rate['sources'], 'every fare figure needs a source'
        for source in rate['sources']:
            assert source['url'].startswith('https://')
            assert len(source['published']) == 10

    # A cap is a ceiling, so it must come with its minimum and be described as such.
    car = next(rate for rate in body['rates'] if rate['mode'] == 'car')
    assert car['basis'] == 'cap' and car['minimum_fare']

    assert body['road_factor'] >= 1
    assert body['starting_points']
    for point in body['starting_points']:
        assert 26 < point['location']['lat'] < 31 and 80 < point['location']['lng'] < 89  # inside Nepal

    assert set(body['no_ride_destinations']) <= set(DESTINATIONS_BY_SLUG)
    assert body['provider']['website'].startswith('https://pathao.com/np')
