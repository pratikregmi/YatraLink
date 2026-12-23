"""Map coordinates for catalog destinations and places.

Every coordinate here was looked up, not estimated: Wikidata (P625) or the
Wikipedia article's coordinates first, then OpenStreetMap where Wikidata had none
(Pottery Square, Tachupal Tole for Dattatreya Square, the Lumbini Monastic Zone, and
the entries marked ``# OpenStreetMap``).

``precision`` tells the UI how to describe a pin:
- ``point``: a single monument or building, so the pin is the place itself.
- ``area``: a town, neighbourhood, lake, park or trek. The pin is a reference point
  inside it, and the UI says so.

A place with no single location (Tharu villages are spread across the Terai)
has no entry. The UI then searches the map by name.
"""

from dataclasses import dataclass
from typing import Literal

Precision = Literal['point', 'area']


@dataclass(frozen=True)
class Location:
    lat: float
    lng: float
    precision: Precision


@dataclass(frozen=True)
class DestinationMap:
    location: Location
    zoom: int


def _point(lat: float, lng: float) -> Location:
    return Location(lat, lng, 'point')


def _area(lat: float, lng: float) -> Location:
    return Location(lat, lng, 'area')


DESTINATION_MAPS: dict[str, DestinationMap] = {
    'kathmandu': DestinationMap(_area(27.71, 85.32), 13),
    # Centred on the old city around Patan Durbar Square, not the municipality centroid.
    'patan': DestinationMap(_area(27.67307, 85.32571), 15),
    'bhaktapur': DestinationMap(_area(27.67222, 85.42778), 15),
    'kirtipur': DestinationMap(_area(27.67806, 85.27694), 15),
    'nagarkot': DestinationMap(_area(27.71833, 85.51806), 13),
    'dhulikhel': DestinationMap(_area(27.61833, 85.55194), 12),
    'bandipur': DestinationMap(_area(27.93802, 84.4067), 15),
    'pokhara': DestinationMap(_area(28.20972, 83.98528), 12),
    'annapurna-region': DestinationMap(_area(28.78333, 83.96667), 9),
    'everest-region': DestinationMap(_area(27.89107, 86.69303), 10),
    'chitwan': DestinationMap(_area(27.5, 84.33333), 10),
    'lumbini': DestinationMap(_area(27.4814, 83.27583), 14),
    # Manang village (OpenStreetMap place node), zoomed out to show Tilicho Lake and Thorong La.
    'manang': DestinationMap(_area(28.66611, 84.02312), 10),
    # Upper Mustang (Wikipedia), zoomed out to cover Jomsom up to Lo Manthang.
    'mustang': DestinationMap(_area(29.08333, 83.91667), 9),
}

PLACE_LOCATIONS: dict[str, Location] = {
    # Manang
    'manang-village': _area(28.66611, 84.02312),  # OpenStreetMap
    'gangapurna-lake': _area(28.66389, 84.0175),
    'tilicho-lake': _area(28.69167, 83.85278),
    'khangsar': _area(28.66972, 83.97333),
    'pisang': _area(28.61673, 84.14991),
    'thorong-la': _point(28.79346, 83.93881),
    # Mustang
    'jomsom': _area(28.78333, 83.73056),
    'marpha': _area(28.75191, 83.68623),  # OpenStreetMap
    'kagbeni': _area(28.83667, 83.78306),
    'muktinath': _point(28.81708, 83.87169),
    'lo-manthang': _area(29.18306, 83.95667),
    # Kathmandu
    'kathmandu-durbar-square': _point(27.70407, 85.30708),
    'swayambhunath': _point(27.715, 85.29),
    'boudhanath': _point(27.72139, 85.36194),
    'pashupatinath': _point(27.7105, 85.34865),
    'thamel': _area(27.71516, 85.31005),
    'garden-of-dreams': _point(27.71417, 85.31472),
    'asan': _area(27.70744, 85.31219),
    'indra-chowk': _area(27.70602, 85.30961),  # OpenStreetMap
    'narayanhiti-palace-museum': _point(27.7156, 85.32009),  # OpenStreetMap
    'kopan-monastery': _point(27.74222, 85.36417),
    # Patan
    'patan-durbar-square': _point(27.67307, 85.32571),
    'patan-museum': _point(27.67344, 85.32522),
    'krishna-mandir': _point(27.67361, 85.325),
    'golden-temple': _point(27.67533, 85.32467),
    'kumbheshwar-temple': _point(27.67667, 85.32583),
    'mahabouddha-temple': _point(27.669, 85.32714),  # OpenStreetMap
    # Bhaktapur
    'bhaktapur-durbar-square': _point(27.67218, 85.42845),
    'nyatapola-temple': _point(27.6714, 85.4293),
    'pottery-square': _point(27.6699, 85.4277),
    'dattatreya-square': _point(27.67354, 85.43508),
    'siddha-pokhari': _area(27.67203, 85.42044),  # OpenStreetMap
    # Kirtipur
    'bagh-bhairab-temple': _point(27.67944, 85.27646),
    # Nagarkot
    'nagarkot-view-tower': _area(27.71833, 85.51806),
    'changu-narayan': _point(27.71639, 85.42778),
    # Dhulikhel and Panauti
    'namo-buddha': _point(27.57111, 85.58417),
    'panauti': _area(27.58333, 85.51667),
    # Pokhara
    'phewa-lake': _area(28.21417, 83.94722),
    'sarangkot': _area(28.24167, 83.96667),
    'world-peace-pagoda': _point(28.20103, 83.94474),
    'davis-falls': _point(28.19008, 83.95924),
    'tal-barahi-temple': _point(28.20745, 83.95344),  # OpenStreetMap
    'gupteshwor-cave': _point(28.18955, 83.95785),
    'bindhyabasini-temple': _point(28.2378, 83.9842),
    'international-mountain-museum': _point(28.18951, 83.98109),  # OpenStreetMap
    'begnas-lake': _area(28.17394, 84.09733),
    # Bandipur (OpenStreetMap)
    'bandipur-bazaar': _area(27.93784, 84.40707),
    'tundikhel-viewpoint': _point(27.94383, 84.40391),
    'siddha-cave': _point(27.94844, 84.4185),
    # Annapurna region
    'poon-hill': _point(28.40004, 83.68954),
    'annapurna-base-camp': _area(28.53, 83.878),
    'ghandruk': _area(28.377, 83.807),
    'annapurna-circuit': _area(28.79467, 83.93737),
    # Everest region (Everest Base Camp is the south base camp in Nepal)
    'everest-base-camp': _point(28.00722, 86.85944),
    'namche-bazaar': _area(27.80444, 86.71),
    'tengboche-monastery': _point(27.836, 86.76394),
    'kala-patthar': _point(27.99583, 86.82842),
    # Chitwan
    'chitwan-national-park': _area(27.5, 84.33333),
    'sauraha': _area(27.57472, 84.49361),
    # Lumbini
    'maya-devi-temple': _point(27.46955, 83.27579),
    'ashoka-pillar': _point(27.46965, 83.27559),
    'lumbini-monastic-zone': _area(27.47858, 83.27586),
}

# Places that intentionally have no pin, because they are not one location.
PLACES_WITHOUT_LOCATION: frozenset[str] = frozenset({'tharu-village'})


# ---------------------------------------------------------------------------
# Map search text. Google Maps shows a named place card for a text search but
# only a bare pin for raw coordinates, so links search by name. Every query ends
# with the province and ", Nepal" so results never land outside Nepal.
# ---------------------------------------------------------------------------

DESTINATION_SEARCH_AREAS: dict[str, str] = {
    'kathmandu': 'Kathmandu, Bagmati Province, Nepal',
    'patan': 'Lalitpur, Bagmati Province, Nepal',
    'bhaktapur': 'Bhaktapur, Bagmati Province, Nepal',
    'kirtipur': 'Kirtipur, Bagmati Province, Nepal',
    'nagarkot': 'Bhaktapur District, Bagmati Province, Nepal',
    'dhulikhel': 'Kavrepalanchok, Bagmati Province, Nepal',
    'bandipur': 'Bandipur, Tanahun, Gandaki Province, Nepal',
    'pokhara': 'Pokhara, Gandaki Province, Nepal',
    'annapurna-region': 'Gandaki Province, Nepal',
    'everest-region': 'Solukhumbu, Koshi Province, Nepal',
    'chitwan': 'Chitwan, Bagmati Province, Nepal',
    'lumbini': 'Lumbini, Lumbini Province, Nepal',
    'manang': 'Manang, Gandaki Province, Nepal',
    'mustang': 'Mustang, Gandaki Province, Nepal',
}

# What to type into the map when the catalog name is not what maps know it by.
DESTINATION_SEARCH_NAMES: dict[str, str] = {
    'dhulikhel': 'Dhulikhel',
    'patan': 'Patan',
    'annapurna-region': 'Annapurna',
    'everest-region': 'Sagarmatha National Park',
}

PLACE_SEARCH_NAMES: dict[str, str] = {
    'golden-temple': 'Hiranya Varna Mahavihar',
    'nagarkot-view-tower': 'Nagarkot View Tower',
    'lumbini-monastic-zone': 'Lumbini Monastic Zone',
    'tharu-village': 'Tharu village',
    'pashupatinath': 'Pashupatinath Temple',
    'asan': 'Asan Tole',
    'tundikhel-viewpoint': 'Tundikhel Bandipur',
    'manang-village': 'Manang village',
    'muktinath': 'Muktinath Temple',
}


def destination_maps_query(slug: str, name: str) -> str:
    area = DESTINATION_SEARCH_AREAS.get(slug, 'Nepal')
    search_name = DESTINATION_SEARCH_NAMES.get(slug, name)
    if area.split(',')[0].strip().lower() == search_name.lower():
        return area
    return f'{search_name}, {area}'


def place_maps_query(destination_slug: str, place_slug: str, name: str) -> str:
    area = DESTINATION_SEARCH_AREAS.get(destination_slug, 'Nepal')
    return f'{PLACE_SEARCH_NAMES.get(place_slug, name)}, {area}'
