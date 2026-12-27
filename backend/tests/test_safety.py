import re

from app.features.explore.catalog import DESTINATIONS_BY_SLUG
from app.features.travel_info import safety
from tests.test_admin_and_guides import client

API = '/api/v1/travel-info/safety'


def test_overview_lists_emergency_numbers_and_sourced_sections() -> None:
    response = client.get(API)
    assert response.status_code == 200, response.text
    body = response.json()
    numbers = {phone['label']: phone['number'] for phone in body['emergency_numbers']}
    assert numbers == {'Tourist Police': '1144', 'Police': '100', 'Ambulance': '102', 'Fire': '101', 'Traffic police': '103'}
    assert body['emergency_sources'] and body['checked'] == safety.CHECKED
    assert body['tourist_police_office']['number'] == '01-5347041'

    sections = {section['slug']: section for section in body['sections']}
    assert set(sections) == {'altitude', 'trekking', 'insurance', 'monsoon'}
    for section in body['sections']:
        assert section['points'] and section['sources'], section['slug']
        assert all(source['url'].startswith('https://') for source in section['sources'])
    assert sections['altitude']['warnings'] and sections['altitude']['warning_title']


def test_no_medicine_doses_are_given() -> None:
    text = client.get(API).text
    assert not re.search(r'\d+\s?mg', text)


def test_every_phone_has_a_dialable_tel_link() -> None:
    phones = list(safety.EMERGENCY_NUMBERS) + [safety.TOURIST_POLICE_OFFICE, safety.HRA_OFFICE]
    phones += [post.phone for local in safety.LOCAL.values() for post in local.posts if post.phone]
    for phone in phones:
        assert re.fullmatch(r'\+?\d{3,13}', phone.tel), phone


def test_local_safety_for_places() -> None:
    response = client.get(f'{API}/places', params=[('destination', 'everest-region'), ('destination', 'kathmandu'), ('destination', 'everest-region')])
    assert response.status_code == 200, response.text
    everest, kathmandu = response.json()
    assert everest['destination']['slug'] == 'everest-region'
    assert everest['high_altitude'] is True and everest['high_altitude_note']
    assert everest['aid_post'] == {'name': 'HRA aid post, Pheriche', 'altitude_m': 4250, 'note': everest['aid_post']['note']}
    assert any(post['place'] == 'Lukla' and post['phone']['number'] == '9852821304' for post in everest['tourist_police'])
    assert kathmandu['high_altitude'] is False and kathmandu['aid_post'] is None
    assert any(post['place'] == 'Thamel' for post in kathmandu['tourist_police'])


def test_places_without_a_listed_post_still_answer() -> None:
    [kirtipur] = client.get(f'{API}/places', params={'destination': 'kirtipur'}).json()
    assert kirtipur['tourist_police'] == [] and kirtipur['high_altitude'] is False
    assert client.get(f'{API}/places', params={'destination': 'atlantis'}).status_code == 404


def test_local_entries_only_name_real_destinations() -> None:
    assert set(safety.LOCAL) <= set(DESTINATIONS_BY_SLUG)
