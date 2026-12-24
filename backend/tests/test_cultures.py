from app.features.cultures.catalog import COMMUNITIES
from app.features.explore.catalog import DESTINATIONS_BY_SLUG
from tests.test_admin_and_guides import client


def test_lists_every_community_with_sources() -> None:
    response = client.get('/api/v1/cultures')
    assert response.status_code == 200
    items = response.json()
    assert [item['slug'] for item in items] == [community.slug for community in COMMUNITIES]
    for item in items:
        assert item['sources'], item['slug']  # every entry says where its facts come from
        assert all(source['url'].startswith('https://') for source in item['sources'])
        assert item['women'] or item['men'], item['slug']
        assert item['festivals'], item['slug']
        assert 'festivals' in item['worn_today']


def test_filters_by_destination_and_names_places() -> None:
    chitwan = client.get('/api/v1/cultures', params={'destination': 'chitwan'}).json()
    assert [item['slug'] for item in chitwan] == ['tharu']
    assert {'slug': 'chitwan', 'name': 'Chitwan'} in chitwan[0]['destinations']
    assert client.get('/api/v1/cultures', params={'destination': 'atlantis'}).status_code == 404


def test_single_community() -> None:
    gurung = client.get('/api/v1/cultures/gurung')
    assert gurung.status_code == 200
    data = gurung.json()
    assert data['self_name'] == 'Tamu'
    assert any(item['name'] == 'Tamu Lhosar' for item in data['festivals'])
    assert client.get('/api/v1/cultures/unknown').status_code == 404


def test_catalog_only_links_real_destinations() -> None:
    for community in COMMUNITIES:
        assert all(slug in DESTINATIONS_BY_SLUG for slug in community.destinations), community.slug
        assert len({community.slug for community in COMMUNITIES}) == len(COMMUNITIES)


def test_galleries_add_up_to_three_photos() -> None:
    for item in client.get('/api/v1/cultures').json():
        photos = ([item['photo']] if item['photo'] else []) + item['gallery']
        assert len(photos) <= 3, item['slug']
        assert len(set(photos)) == len(photos), item['slug']
        if not item['photo']:
            assert item['gallery'] == [], item['slug']  # no gallery without a main photo
