import re

from app.features.explore.catalog import DESTINATIONS_BY_SLUG
from app.features.travel_info.catalog import PERMITS, POPULAR_MONTHS
from tests.test_admin_and_guides import client

BASE = '/api/v1/travel-info'
AMOUNT = re.compile(r'^(NPR|USD) [\d,]+( per (day|person per day))?$|^Free$')


def test_overview_lists_sourced_permits_and_seasons() -> None:
    response = client.get(BASE)
    assert response.status_code == 200
    data = response.json()
    assert data['checked'] and 'Confirm them' in data['notice']
    assert len(data['permits']) == len(PERMITS)
    for permit in data['permits']:
        assert permit['sources'] and all(source['url'].startswith('https://') for source in permit['sources'])
        assert permit['kind_label']
        # An amount is shown only in a clear format; a permit without amounts must explain why.
        assert all(AMOUNT.match(fee['amount']) for fee in permit['fees']), permit['fees']
        assert permit['fees'] or permit['fee_note']
    assert [season['name'] for season in data['seasons']] == ['Spring', 'Monsoon', 'Autumn', 'Winter']
    months = sorted(month for season in data['seasons'] for month in season['months'])
    assert months == list(range(1, 13))
    assert data['guide_rule']['sources'] and data['season_sources']
    assert 'Upper Mustang' in data['guide_rule']['exception']


def test_destination_info_for_a_trek_with_the_guide_rule() -> None:
    data = client.get(f'{BASE}/destinations/annapurna-region').json()
    assert data['destination']['name'] == 'Annapurna Region'
    assert [permit['slug'] for permit in data['permits']] == ['acap', 'tims']
    assert data['guide_rule']['text'].startswith('Since 1 April 2023') and data['guide_rule']['exception'] == ''
    months = data['season']['months']
    assert len(months) == 12
    assert [month['month'] for month in months if month['popular']] == [3, 4, 5, 10, 11]
    assert [month['month'] for month in months if month['monsoon']] == [6, 7, 8, 9]
    assert data['season']['best_time'] == DESTINATIONS_BY_SLUG['annapurna-region'].best_time


def test_everest_shows_the_local_exception_and_mustang_the_rain_shadow() -> None:
    everest = client.get(f'{BASE}/destinations/everest-region').json()
    assert {permit['slug'] for permit in everest['permits']} == {'sagarmatha-national-park', 'khumbu-municipality-fee'}
    assert 'local government rejected the rule' in everest['guide_rule']['exception']

    mustang = client.get(f'{BASE}/destinations/mustang').json()
    assert 'upper-mustang-rap' in [permit['slug'] for permit in mustang['permits']]
    assert all(month['dry_in_monsoon'] for month in mustang['season']['months'] if month['monsoon'])


def test_city_without_permits_still_gets_seasons_and_climate() -> None:
    data = client.get(f'{BASE}/destinations/pokhara').json()
    assert data['permits'] == [] and data['guide_rule'] is None
    assert data['season']['climate']['summer_rain'] > data['season']['climate']['winter_rain']
    assert '3,345 mm' in data['season']['note']
    assert client.get(f'{BASE}/destinations/nagarkot').json()['season']['climate'] is None


def test_permits_for_several_destinations_and_unknown_places() -> None:
    response = client.get(f'{BASE}/permits', params=[('destination', 'chitwan'), ('destination', 'mustang')])
    assert response.status_code == 200
    assert [permit['slug'] for permit in response.json()] == ['acap', 'tims', 'upper-mustang-rap', 'chitwan-national-park']
    assert client.get(f'{BASE}/permits').json() == []
    assert client.get(f'{BASE}/permits', params={'destination': 'atlantis'}).status_code == 404
    assert client.get(f'{BASE}/destinations/atlantis').status_code == 404


def test_every_destination_has_season_months() -> None:
    assert set(POPULAR_MONTHS) == set(DESTINATIONS_BY_SLUG)
    for slug in DESTINATIONS_BY_SLUG:
        assert any(month['popular'] for month in client.get(f'{BASE}/destinations/{slug}').json()['season']['months'])
