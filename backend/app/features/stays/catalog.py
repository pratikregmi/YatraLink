"""Places to stay in each destination, and where in town to look for them.

Content rules (same spirit as the explore catalog):
- Every stay is a real, named property found in public sources: its own website
  (checked to be live in December 2026), its OpenStreetMap entry, or the operator's
  own lodge page. ``sources`` lists them so travelers can check for themselves.
- No prices, star ratings, review scores, room availability or "best" claims. Those
  change and must never be invented.
- An award or listing is shown only when a published source says so; ``sources`` on
  the recognition links to it. Nothing here means YatraLink has inspected a stay.
- YatraLink takes no bookings for these stays and has no deals with them. The UI
  sends travelers to the stay's own website, or to a map, to book directly.
- ``altitude_m`` is the operator's own figure, used for trekking lodges where it matters.
- ``location`` is the OpenStreetMap position when the stay is mapped there. Unmapped
  stays have none and the UI searches the map by name.
"""

from dataclasses import dataclass
from typing import Literal

StayKind = Literal['luxury', 'heritage', 'resort', 'hotel', 'jungle_lodge', 'trek_lodge', 'guesthouse']

KIND_LABELS: dict[str, str] = {
    'luxury': 'Luxury',
    'heritage': 'Heritage stay',
    'resort': 'Resort',
    'hotel': 'Hotel',
    'jungle_lodge': 'Jungle lodge',
    'trek_lodge': 'Trekking lodge',
    'guesthouse': 'Guesthouse',
}

NOTICE = (
    'YatraLink lists these stays from public sources: their own websites, OpenStreetMap and press '
    'reports. We have not inspected them, they do not pay us, and we do not take bookings for them. '
    'Book directly with the stay, and check prices, availability and conditions yourself.'
)


@dataclass(frozen=True)
class Source:
    label: str
    url: str
    date: str = ''


@dataclass(frozen=True)
class Recognition:
    title: str
    detail: str
    year: int
    sources: tuple[Source, ...]


@dataclass(frozen=True)
class Stay:
    slug: str
    name: str
    destination: str
    kind: StayKind
    area: str
    description: str
    sources: tuple[Source, ...]
    website: str = ''
    location: tuple[float, float] | None = None
    place_slug: str = ''
    altitude_m: int | None = None
    former_name: str = ''
    recognitions: tuple[Recognition, ...] = ()
    photo: str = ''
    maps_name: str = ''


@dataclass(frozen=True)
class StayArea:
    """A part of town, or a village on a trek, where stays cluster."""

    destination: str
    name: str
    description: str
    good_for: str
    place_slug: str = ''
    trek_stop: bool = False


def _osm(kind: str, osm_id: int) -> Source:
    return Source('OpenStreetMap', f'https://www.openstreetmap.org/{kind}/{osm_id}')


def _site(url: str) -> Source:
    return Source('Official website', url)


MLN = 'Mountain Lodges of Nepal'


def _mln(slug: str) -> str:
    return f'https://mountainlodgesofnepal.com/lodges/{slug}-lodge/'


TIME_2026 = Recognition(
    title="TIME World's Greatest Places 2026",
    detail=(
        "Named on TIME's list of the World's Greatest Places of 2026, which called the 14-room, stone-built "
        'lodge the first upscale accommodation in the region. Reported as the only property in Nepal on the list.'
    ),
    year=2026,
    sources=(
        Source('TIME', 'https://time.com/collection/worlds-greatest-places/2026/manang-lodge/', '2026-03-12'),
        Source(
            'The Kathmandu Post',
            'https://kathmandupost.com/money/2026/03/15/manang-lodge-named-among-time-s-world-s-greatest-places-to-stay',
            '2026-03-15',
        ),
        Source(
            'The Himalayan Times',
            'https://thehimalayantimes.com/nepal/time-names-mountain-lodges-of-nepal-manang-among-worlds-greatest-places-of-2026',
            '2026-03-15',
        ),
    ),
)

ROBB_REPORT_2026 = Recognition(
    title="No. 1, Robb Report's 50 Greatest Luxury Hotels on Earth 2026",
    detail=(
        "Ranked first in Robb Report's 2026 list of the 50 Greatest Luxury Hotels on Earth, chosen by a panel "
        'of 24 luxury travel specialists.'
    ),
    year=2026,
    sources=(
        Source(
            'The Himalayan Times',
            'https://thehimalayantimes.com/business/nepals-shinta-mani-mustang-crowned-worlds-best-luxury-hotel',
            '2026-07-27',
        ),
        Source(
            'ShareSansar',
            'https://www.sharesansar.com/newsdetail/shinta-mani-mustang-named-worlds-no-1-luxury-hotel-putting-nepal-on-the-global-luxury-tourism-map-2026-07-27',
            '2026-07-27',
        ),
    ),
)


STAYS: tuple[Stay, ...] = (
    # ---------------------------------------------------------------- Kathmandu
    Stay(
        'dwarikas-hotel', "The Dwarika's Hotel", 'kathmandu', 'heritage', 'Battisputali, near Pashupatinath',
        'A heritage hotel of brick courtyards, decorated with antique carved Newar woodwork collected and '
        'restored over decades.',
        (_site('https://www.dwarikas.com/'), _osm('way', 120435367)),
        website='https://www.dwarikas.com/', location=(27.70496, 85.34259), photo='stay-dwarikas',
    ),
    Stay(
        'hotel-yak-and-yeti', 'Hotel Yak & Yeti', 'kathmandu', 'luxury', 'Durbar Marg',
        'A large hotel on Durbar Marg, near the Narayanhiti palace museum. Part of it is the old Lal Durbar, '
        'a Rana-era palace.',
        (_site('https://www.yakandyeti.com/'), _osm('way', 326315135)),
        website='https://www.yakandyeti.com/', location=(27.71151, 85.31998), place_slug='narayanhiti-palace-museum',
    ),
    Stay(
        'kathmandu-guest-house', 'Kathmandu Guest House', 'kathmandu', 'hotel', 'Thamel',
        'A long-running Thamel landmark with a garden courtyard, in the middle of the traveler district.',
        (_site('https://ktmgh.com/'), _osm('node', 8697027809)),
        website='https://ktmgh.com/', location=(27.71558, 85.31012), place_slug='thamel',
    ),
    Stay(
        'hotel-shanker', 'Hotel Shanker', 'kathmandu', 'heritage', 'Lazimpat',
        'A hotel in a former Rana-era palace with lawns, a short walk north of Thamel.',
        (_site('https://www.shankerhotel.com.np/'), _osm('node', 558561826)),
        website='https://www.shankerhotel.com.np/', location=(27.71893, 85.31992),
    ),
    Stay(
        'aloft-kathmandu-thamel', 'Aloft Kathmandu Thamel', 'kathmandu', 'hotel', 'Thamel',
        'A modern international chain hotel on the edge of Thamel.',
        (_site('https://www.aloftkathmanduthamel.com'), _osm('node', 8524212393)),
        website='https://www.aloftkathmanduthamel.com', location=(27.71586, 85.31322), place_slug='thamel',
    ),
    Stay(
        'kathmandu-marriott', 'Kathmandu Marriott Hotel', 'kathmandu', 'hotel', 'Naxal',
        'A modern international chain hotel in Naxal, a short ride from Thamel and Durbar Marg.',
        (_site('https://www.marriott.com/en-us/hotels/ktmmc-kathmandu-marriott-hotel/'), _osm('node', 7722402943)),
        website='https://www.marriott.com/en-us/hotels/ktmmc-kathmandu-marriott-hotel/', location=(27.71301, 85.32448),
    ),
    # ---------------------------------------------------------------- Patan
    Stay(
        'hotel-himalaya-patan', 'Hotel Himalaya', 'patan', 'hotel', 'Kupondole, Lalitpur',
        'A long-established hotel on the Lalitpur side of the Bagmati, a short ride from Patan Durbar Square.',
        (_site('https://www.hotelhimalaya.com/'), _osm('way', 183471604)),
        website='https://www.hotelhimalaya.com/', location=(27.68428, 85.31947),
    ),
    # ---------------------------------------------------------------- Nagarkot
    Stay(
        'club-himalaya-nagarkot', 'Club Himalaya', 'nagarkot', 'hotel', 'Nagarkot ridge',
        'A hotel on the Nagarkot ridge, a short walk from the sunrise viewpoints.',
        (_site('https://www.clubhimalaya.com/'), _osm('node', 2054039408)),
        website='https://www.clubhimalaya.com/', location=(27.71648, 85.52074), place_slug='nagarkot-view-tower',
    ),
    Stay(
        'hotel-mystic-mountain', 'Hotel Mystic Mountain', 'nagarkot', 'hotel', 'South of the Nagarkot ridge',
        'A hillside hotel on the southern slopes below Nagarkot, looking out over the valley.',
        (_site('https://www.hotelmysticmountain.com/'), _osm('way', 917675504)),
        website='https://www.hotelmysticmountain.com/', location=(27.69865, 85.52457),
    ),
    # ---------------------------------------------------------------- Dhulikhel
    Stay(
        'dwarikas-sanctuary-dhulikhel', "Dwarika's Sanctuary, Dhulikhel", 'dhulikhel', 'resort', 'East of Dhulikhel',
        "A wellness retreat from the Dwarika's group on the hillside east of Dhulikhel.",
        (_site('https://www.dwarikas.com/sanctuary'), _osm('way', 341780533)),
        website='https://www.dwarikas.com/sanctuary', location=(27.61522, 85.57036),
        former_name="Dwarika's Resort Dhulikhel",
    ),
    Stay(
        'dhulikhel-mountain-resort', 'Dhulikhel Mountain Resort', 'dhulikhel', 'resort', 'Dhulikhel area',
        'A resort in the hills around Dhulikhel.',
        (_site('https://www.dhulikhelmountainresort.com/'),),
        website='https://www.dhulikhelmountainresort.com/', maps_name='Dhulikhel Mountain Resort',
    ),
    Stay(
        'hotel-sarathi-dhulikhel', 'Hotel Sarathi', 'dhulikhel', 'hotel', 'Dhulikhel',
        'A hotel on the eastern side of Dhulikhel town.',
        (_site('https://www.sarathihotel.com/'), _osm('relation', 14298553)),
        website='https://www.sarathihotel.com/', location=(27.61625, 85.56841),
    ),
    # ---------------------------------------------------------------- Bandipur
    Stay(
        'the-old-inn-bandipur', 'The Old Inn', 'bandipur', 'heritage', 'Bandipur Bazaar',
        'A restored Newar townhouse on the car-free bazaar, with an older mansion next door turned into '
        'more guest rooms. Run by Rural Heritage.',
        (_site('https://rural-heritage.com/the-old-inn'), _osm('way', 340743765)),
        website='https://rural-heritage.com/the-old-inn', location=(27.93775, 84.40667), place_slug='bandipur-bazaar',
    ),
    Stay(
        'bandipur-mountain-resort', 'Bandipur Mountain Resort', 'bandipur', 'resort', 'North end of Bandipur',
        'A hotel on the ridge at the edge of town, a few minutes on foot from the bazaar.',
        (_site('https://www.bandipurmountainresort.com/'), _osm('node', 12804380435)),
        website='https://www.bandipurmountainresort.com/', location=(27.94363, 84.40374),
    ),
    Stay(
        'bandipur-eco-hotel', 'Bandipur Eco Hotel', 'bandipur', 'guesthouse', 'Bandipur old town',
        'A small hotel in the old town, close to the main bazaar.',
        (_site('http://www.bandipurecohotel.com/'), _osm('node', 6489969498)),
        website='http://www.bandipurecohotel.com/', location=(27.94164, 84.40514),
    ),
    # ---------------------------------------------------------------- Pokhara
    Stay(
        'fish-tail-lodge', 'Fish Tail Lodge', 'pokhara', 'hotel', 'Far shore of Phewa Lake, near the dam',
        'A lakeside hotel in gardens on the far shore of Phewa Lake, reached by a short raft ferry.',
        (_site('https://www.fishtail-lodge.com/'), _osm('way', 120510479)),
        website='https://www.fishtail-lodge.com/', location=(28.20082, 83.9639), place_slug='phewa-lake',
    ),
    Stay(
        'temple-tree-resort', 'Temple Tree Resort & Spa', 'pokhara', 'resort', 'Lakeside',
        'A resort in Lakeside, a few minutes on foot from the lake.',
        (_site('https://templetreenepal.com/'), _osm('way', 369194643)),
        website='https://templetreenepal.com/', location=(28.206, 83.96346), place_slug='phewa-lake',
    ),
    Stay(
        'hotel-barahi', 'Hotel Barahi', 'pokhara', 'hotel', 'Lakeside',
        'A hotel in the middle of Lakeside, close to the lake shore and the boats to Tal Barahi.',
        (_site('https://www.barahi.com/'), _osm('way', 120638652)),
        website='https://www.barahi.com/', location=(28.20803, 83.95849), place_slug='tal-barahi-temple',
    ),
    Stay(
        'waterfront-resort', 'Waterfront Resort', 'pokhara', 'resort', 'North Lakeside',
        'A resort by the water at the quieter north end of Lakeside, run by the KGH group.',
        (_site('https://ktmgh.com/wfresort/waterfront/'), _osm('way', 338653865)),
        website='https://ktmgh.com/wfresort/waterfront/', location=(28.22196, 83.95135), place_slug='phewa-lake',
    ),
    Stay(
        'pokhara-grande', 'Pokhara Grande', 'pokhara', 'hotel', 'South of Lakeside',
        'A large hotel south of Lakeside, towards the Pardi dam and Davis Falls.',
        (_site('https://pokharagrande.com/'), _osm('way', 404670071)),
        website='https://pokharagrande.com/', location=(28.19177, 83.97453), place_slug='davis-falls',
    ),
    Stay(
        'pavilions-himalayas', 'The Pavilions Himalayas', 'pokhara', 'resort', 'Countryside south-west of Phewa Lake',
        'An eco-resort of villas on farmland in the hills across the lake from the city.',
        (_site('https://www.pavilionshotels.com/destinations/himalayas/'), _osm('way', 433245732)),
        website='https://www.pavilionshotels.com/destinations/himalayas/', location=(28.18084, 83.9317),
    ),
    Stay(
        'tiger-mountain-pokhara-lodge', 'Tiger Mountain Pokhara Lodge', 'pokhara', 'resort', 'Ridge above Pokhara',
        'A lodge on a ridge above the city, facing the Annapurna range.',
        (_site('https://tigermountainpokhara.com/'),),
        website='https://tigermountainpokhara.com/', maps_name='Tiger Mountain Pokhara Lodge',
    ),
    # ---------------------------------------------------------------- Annapurna region
    Stay(
        'mln-ghandruk', f'{MLN} – Ghandruk', 'annapurna-region', 'trek_lodge', 'Top of Ghandruk village',
        'An 18-room lodge at the top of the Gurung village of Ghandruk, on the Ghorepani and Annapurna Base '
        'Camp routes.',
        (Source(f'{MLN} lodge page', _mln('ghandruk')),),
        website=_mln('ghandruk'), place_slug='ghandruk', altitude_m=1981, maps_name='Mountain Lodges of Nepal Ghandruk',
    ),
    Stay(
        'mln-landruk', f'{MLN} – Landruk', 'annapurna-region', 'trek_lodge', 'Landruk, across the Modi Khola from Ghandruk',
        'A lodge halfway up the hillside at Landruk, on the far side of the Modi Khola valley from Ghandruk.',
        (Source(f'{MLN} lodge page', _mln('landruk')),),
        website=_mln('landruk'), altitude_m=1639, maps_name='Landruk',
    ),
    Stay(
        'mln-dhampus', f'{MLN} – Dhampus', 'annapurna-region', 'trek_lodge', 'Dhampus',
        'A lodge on the Dhampus ridge, close to Pokhara, looking across to the Annapurna range and Machhapuchhre.',
        (Source(f'{MLN} lodge page', _mln('dhampus')),),
        website=_mln('dhampus'), altitude_m=1740, maps_name='Dhampus',
    ),
    Stay(
        'mln-birethanti', f'{MLN} – Birethanti', 'annapurna-region', 'trek_lodge', 'Birethanti, by the Modi Khola',
        'A lodge beside the suspension bridge over the Modi Khola, where many Poon Hill treks begin or end.',
        (Source(f'{MLN} lodge page', _mln('birethanti')),),
        website=_mln('birethanti'), place_slug='poon-hill', altitude_m=1097, maps_name='Birethanti',
    ),
    # ---------------------------------------------------------------- Everest region
    Stay(
        'hotel-everest-view', 'Hotel Everest View', 'everest-region', 'hotel', 'Syangboche, above Namche Bazaar',
        'A hotel built in the early 1970s on the ridge above Namche, with a terrace that looks out to Everest '
        'and Ama Dablam. It sits higher than Namche, so plan your acclimatisation.',
        (_site('https://www.hoteleverestview.com/'), _osm('way', 539960397)),
        website='https://www.hoteleverestview.com/', location=(27.81671, 86.72351), place_slug='namche-bazaar',
    ),
    Stay(
        'mln-lukla', f'{MLN} – Lukla', 'everest-region', 'trek_lodge', 'End of Lukla bazaar',
        'A lodge at the far end of Lukla bazaar, about ten minutes on foot from the airport.',
        (Source(f'{MLN} lodge page', _mln('lukla')),),
        website=_mln('lukla'), altitude_m=2840, maps_name='Mountain Lodges of Nepal Lukla',
    ),
    Stay(
        'mln-namche', f'{MLN} – Namche', 'everest-region', 'trek_lodge', 'Upper Namche Bazaar',
        'A two-storey lodge on the upper slopes of Namche, the Sherpa capital, close to the national park office.',
        (Source(f'{MLN} lodge page', _mln('namche')), _osm('way', 300645654)),
        website=_mln('namche'), location=(27.80475, 86.71277), place_slug='namche-bazaar', altitude_m=3440,
        former_name='Yeti Mountain Home Namche',
    ),
    Stay(
        'mln-deboche', f'{MLN} – Deboche', 'everest-region', 'trek_lodge', 'Deboche, below Tengboche',
        'A lodge in the quiet monastic village of Deboche, just past Tengboche on the way to Everest Base Camp.',
        (Source(f'{MLN} lodge page', _mln('deboche')),),
        website=_mln('deboche'), place_slug='tengboche-monastery', altitude_m=3730, maps_name='Deboche',
    ),
    Stay(
        'mln-kongde', f'{MLN} – Kongde', 'everest-region', 'trek_lodge', 'Slopes of Kongde Ri, above Namche',
        'A remote lodge high on the slopes of Kongde Ri, facing Everest across the valley. It is far above '
        'Namche, so arrive acclimatised.',
        (Source(f'{MLN} lodge page', _mln('kongde')),),
        website=_mln('kongde'), altitude_m=4250, maps_name='Kongde',
    ),
    # ---------------------------------------------------------------- Chitwan
    Stay(
        'barahi-jungle-lodge', 'Barahi Jungle Lodge', 'chitwan', 'jungle_lodge', 'Meghauli, western Chitwan',
        'A lodge at Meghauli on the quieter western side of Chitwan National Park.',
        (_site('https://barahi.com/properties/barahi-jungle-lodge/'), _osm('node', 3741083586)),
        website='https://barahi.com/properties/barahi-jungle-lodge/', location=(27.56886, 84.19582),
        place_slug='chitwan-national-park',
    ),
    Stay(
        'meghauli-serai', 'Meghauli Serai, A Taj Safari', 'chitwan', 'jungle_lodge', 'Meghauli, western Chitwan',
        'A Taj Safaris lodge on the edge of the national park at Meghauli, with jeep and canoe safaris and '
        'Tharu village visits.',
        (_site('https://www.tajhotels.com/en-in/hotels/meghauli-serai-chitwan-national-park'),),
        website='https://www.tajhotels.com/en-in/hotels/meghauli-serai-chitwan-national-park',
        place_slug='chitwan-national-park', maps_name='Meghauli Serai',
    ),
    Stay(
        'tiger-tops-tharu-lodge', 'Tiger Tops Tharu Lodge', 'chitwan', 'jungle_lodge', 'Western edge of the national park',
        'A lodge built in the style of a Tharu longhouse, on farmland at the western edge of the park.',
        (_site('https://www.tigertops.com/'), _osm('node', 3743792763)),
        website='https://www.tigertops.com/', location=(27.56731, 84.10378), place_slug='tharu-village',
    ),
    Stay(
        'kasara-chitwan', 'Kasara Chitwan', 'chitwan', 'resort', 'Edge of Chitwan National Park',
        'A resort on the edge of Chitwan National Park.',
        (_site('https://kasararesort.com/'),),
        website='https://kasararesort.com/', place_slug='chitwan-national-park', maps_name='Kasara Resort Chitwan',
    ),
    Stay(
        'happy-lemon-tree-lodge', 'Happy Lemon Tree Lodge', 'chitwan', 'guesthouse', 'Sauraha',
        'A smaller lodge in Sauraha, the village most visitors use as a base for the park.',
        (_site('https://www.happylemontreelodge.com/'), _osm('node', 5911890137)),
        website='https://www.happylemontreelodge.com/', location=(27.58163, 84.49101), place_slug='sauraha',
    ),
    # ---------------------------------------------------------------- Lumbini
    Stay(
        'lumbini-hokke-hotel', 'Lumbini Hokke Hotel', 'lumbini', 'hotel', 'North of the Monastic Zone',
        'A Japanese-style hotel on the northern edge of the Lumbini Monastic Zone.',
        (_site('https://hokkelumbini.com/'), _osm('node', 2218694133)),
        website='https://hokkelumbini.com/', location=(27.49352, 83.27911), place_slug='lumbini-monastic-zone',
    ),
    # ---------------------------------------------------------------- Manang
    Stay(
        'mln-manang', f'{MLN} – Manang', 'manang', 'trek_lodge', 'Manang village',
        'A 14-room, stone-built lodge above the Marsyangdi valley, with heated blankets and big windows '
        'facing Gangapurna and the Annapurna range. A comfortable base for the rest day before Tilicho Lake '
        'or the Thorong La.',
        (Source(f'{MLN} lodge page', _mln('manang')),),
        website=_mln('manang'), place_slug='manang-village', altitude_m=3500,
        recognitions=(TIME_2026,), maps_name='Mountain Lodges of Nepal Manang',
    ),
    Stay(
        'mln-chame', f'{MLN} – Chame', 'manang', 'trek_lodge', 'Chame, Manang district headquarters',
        'A lodge in Chame, the district headquarters and a common overnight stop on the way up the '
        'Annapurna Circuit.',
        (Source(f'{MLN} lodge page', _mln('chame')),),
        website=_mln('chame'), altitude_m=2650, maps_name='Chame, Manang',
    ),
    # ---------------------------------------------------------------- Mustang
    Stay(
        'shinta-mani-mustang', 'Shinta Mani Mustang', 'mustang', 'luxury', 'Kali Gandaki valley, near Jomsom',
        'A 29-room retreat designed by Bill Bensley in the Kali Gandaki valley near Jomsom, run by the Sherpa '
        'Hospitality Group. It opened under this name in 2023.',
        (
            Source('The Himalayan Times', ROBB_REPORT_2026.sources[0].url, '2026-07-27'),
            Source('Mr & Mrs Smith (Hyatt)', 'https://www.hyatt.com/mr-and-mrs-smith/en-US/m0708-shinta-mani-mustang'),
        ),
        website='https://www.hyatt.com/mr-and-mrs-smith/en-US/m0708-shinta-mani-mustang', place_slug='jomsom',
        former_name='Moksha Mustang', recognitions=(ROBB_REPORT_2026,), maps_name='Shinta Mani Mustang',
    ),
    Stay(
        'oms-home-jomsom', "Om's Home", 'mustang', 'hotel', 'Jomsom, near the airport',
        'A long-running hotel in the middle of Jomsom, a few minutes on foot from the airport.',
        (_site('https://omshomejomsom.com/'), _osm('node', 1548806648)),
        website='https://omshomejomsom.com/', location=(28.78293, 83.72509), place_slug='jomsom',
    ),
    Stay(
        'hotel-grand-shambala', 'Hotel Grand Shambala', 'mustang', 'hotel', 'Ranipauwa, below Muktinath Temple',
        'A hotel in Ranipauwa, the village where pilgrims and trekkers stay below Muktinath Temple.',
        (_site('https://hotelgrandshambala.com/'), _osm('way', 1100817700)),
        website='https://hotelgrandshambala.com/', location=(28.81552, 83.86383), place_slug='muktinath',
    ),
    Stay(
        'royal-mustang-resort', 'Royal Mustang Resort', 'mustang', 'hotel', 'Just outside the walls of Lo Manthang',
        'A small hotel outside the city walls of Lo Manthang in Upper Mustang. Upper Mustang needs a '
        'restricted-area permit, which a registered agency arranges.',
        (_osm('way', 351384195),),
        location=(29.182, 83.9534), place_slug='lo-manthang',
    ),
)


STAY_AREAS: tuple[StayArea, ...] = (
    StayArea(
        'kathmandu', 'Thamel', 'The traveler district: guesthouses and hotels at every budget, cafes, gear shops '
        'and nightlife. Busy and noisy in the evening.', 'First visit, budget travel, trek preparation', 'thamel',
    ),
    StayArea(
        'kathmandu', 'Boudha', 'Guesthouses and hotels around the great stupa, quieter after dark, with '
        'monasteries and Tibetan cafes.', 'A calmer stay, Buddhist culture', 'boudhanath',
    ),
    StayArea(
        'kathmandu', 'Durbar Marg, Lazimpat and Naxal', 'Larger hotels and international chains near the old '
        'palace and the embassies, a short walk or ride from Thamel.', 'Business trips, families, more space',
        'narayanhiti-palace-museum',
    ),
    StayArea(
        'patan', 'Around Patan Durbar Square', 'Small guesthouses and restored Newar houses in the lanes near '
        'the square.', 'Heritage, walking the old town early and late', 'patan-durbar-square',
    ),
    StayArea(
        'patan', 'Jhamsikhel and Kupondole', 'Leafy neighbourhoods with cafes and mid-size hotels between Patan '
        'and Kathmandu.', 'Longer stays, cafes',
    ),
    StayArea(
        'bhaktapur', 'Old town near Durbar and Taumadhi squares', 'Family-run guesthouses in old brick houses, '
        'many with rooftop views. The town is quiet once the day visitors leave.', 'Seeing the squares at dawn '
        'and dusk', 'bhaktapur-durbar-square',
    ),
    StayArea(
        'kirtipur', 'Kathmandu or Patan, or a homestay in town', 'Most visitors come on a day trip; a few '
        'community homestays in the old town offer a night with a local family.', 'A day trip, or a homestay',
    ),
    StayArea(
        'nagarkot', 'The Nagarkot ridge', 'Hotels line the ridge so guests can walk to a viewpoint for '
        'sunrise.', 'Sunrise views', 'nagarkot-view-tower',
    ),
    StayArea(
        'dhulikhel', 'Dhulikhel hillside', 'Resorts on the slopes outside town face the eastern Himalaya; the '
        'old town has a few simpler hotels.', 'Mountain views near Kathmandu, walks to Namo Buddha',
    ),
    StayArea(
        'bandipur', 'Bandipur Bazaar', 'Heritage inns and small guesthouses in the old Newar houses on the '
        'car-free main street.', 'A slow night in a heritage town', 'bandipur-bazaar',
    ),
    StayArea(
        'pokhara', 'Lakeside', 'Most of Pokhara’s hotels, guesthouses and cafes, along the east shore of '
        'Phewa Lake.', 'First visit, walking to the lake and restaurants', 'phewa-lake',
    ),
    StayArea(
        'pokhara', 'Damside', 'A quieter area at the south end of the lake with older hotels and views up the lake.',
        'A calmer stay close to Lakeside',
    ),
    StayArea(
        'pokhara', 'Sarangkot', 'Lodges on the hilltop above the lake, close to the paragliding launch and '
        'sunrise viewpoint.', 'Sunrise mountain views', 'sarangkot',
    ),
    StayArea(
        'pokhara', 'Begnas Lake', 'Small resorts and guesthouses around the quieter lake east of the city.',
        'Countryside, quiet', 'begnas-lake',
    ),
    StayArea(
        'annapurna-region', 'Ghorepani', 'Tea houses in the village below Poon Hill; trekkers sleep here and climb '
        'to the viewpoint before sunrise.', 'Poon Hill sunrise', 'poon-hill', trek_stop=True,
    ),
    StayArea(
        'annapurna-region', 'Ghandruk', 'Lodges and homestays in the Gurung village, one of the larger stops in the '
        'region.', 'Culture, short treks from Pokhara', 'ghandruk', trek_stop=True,
    ),
    StayArea(
        'annapurna-region', 'Lodges on the Annapurna Base Camp trail', 'Simple tea houses in the villages up the '
        'Modi Khola to the Sanctuary. Rooms are small and fill up in peak season.', 'Annapurna Base Camp',
        'annapurna-base-camp', trek_stop=True,
    ),
    StayArea(
        'everest-region', 'Lukla', 'Lodges near the airstrip for the first and last night of a trek, useful when '
        'flights are delayed by weather.', 'Arriving and leaving by air', trek_stop=True,
    ),
    StayArea(
        'everest-region', 'Namche Bazaar', 'The largest village in the Khumbu, with lodges, bakeries and shops. '
        'Most trekkers stay two nights to acclimatise.', 'Acclimatisation, the Saturday market', 'namche-bazaar',
        trek_stop=True,
    ),
    StayArea(
        'everest-region', 'Tengboche and Deboche', 'A few lodges near the monastery, with views of Ama Dablam.',
        'Monastery visits, Mani Rimdu', 'tengboche-monastery', trek_stop=True,
    ),
    StayArea(
        'everest-region', 'Dingboche to Gorak Shep', 'Simple high-altitude tea houses on the last days to Everest '
        'Base Camp; the higher you go, the more basic and cold the rooms.', 'Everest Base Camp, Kala Patthar',
        'everest-base-camp', trek_stop=True,
    ),
    StayArea(
        'chitwan', 'Sauraha', 'The main village by the park entrance, with lodges of every budget within walking '
        'distance of the river.', 'Most visitors, walking to activities', 'sauraha',
    ),
    StayArea(
        'chitwan', 'Meghauli and the western park edge', 'Fewer, more remote lodges that run their own safaris.',
        'A quieter wildlife stay', 'chitwan-national-park',
    ),
    StayArea(
        'lumbini', 'Lumbini Bazaar', 'Hotels and guesthouses in the small town by the south gate of the sacred '
        'garden.', 'Walking to Maya Devi Temple', 'maya-devi-temple',
    ),
    StayArea(
        'lumbini', 'Around the Monastic Zone', 'Hotels on the edge of the zone; some monasteries also have simple '
        'rooms for pilgrims. Ask at the monastery.', 'Pilgrims, quiet mornings', 'lumbini-monastic-zone',
    ),
    StayArea(
        'manang', 'Chame and Pisang', 'Lodge villages on the way up the Marsyangdi valley, a day apart.',
        'Breaking the climb to Manang', 'pisang', trek_stop=True,
    ),
    StayArea(
        'manang', 'Manang village', 'The biggest choice of lodges in the upper valley. Plan two nights for the rest '
        'day.', 'Acclimatisation, Gangapurna Lake', 'manang-village', trek_stop=True,
    ),
    StayArea(
        'manang', 'Khangsar, Shree Kharka and Tilicho Base Camp', 'Simple lodges on the side trek to Tilicho Lake. '
        'Base camp, at about 4,150 m, is the last place to sleep; nothing is open above it.', 'Tilicho Lake',
        'tilicho-lake', trek_stop=True,
    ),
    StayArea(
        'manang', 'Yak Kharka, Thorong Phedi and High Camp', 'Basic lodges below the pass. Trekkers sleep at Thorong '
        'Phedi or High Camp and leave before dawn for the Thorong La.', 'Crossing the Thorong La', 'thorong-la',
        trek_stop=True,
    ),
    StayArea(
        'mustang', 'Ranipauwa (Muktinath)', 'The village below Muktinath Temple, where trekkers coming over the Thorong '
        'La spend their first night down.', 'Muktinath, after the pass', 'muktinath', trek_stop=True,
    ),
    StayArea(
        'mustang', 'Jomsom', 'The district headquarters, with the airport and the widest choice of hotels.',
        'Flights to Pokhara, onward travel', 'jomsom',
    ),
    StayArea(
        'mustang', 'Marpha and Kagbeni', 'Lodges in two old stone villages on the Kali Gandaki, quieter than Jomsom.',
        'Village character', 'kagbeni', trek_stop=True,
    ),
    StayArea(
        'mustang', 'Lo Manthang', 'Lodges inside and just outside the walled city, for travelers with an Upper '
        'Mustang permit.', 'Upper Mustang', 'lo-manthang', trek_stop=True,
    ),
)


STAYS_BY_SLUG: dict[str, Stay] = {stay.slug: stay for stay in STAYS}
