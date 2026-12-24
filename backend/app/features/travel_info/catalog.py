"""Permits, entry fees and seasons for the destinations YatraOne covers.

Every fee here is a figure published by the sources listed with it, as checked on
CHECKED. The official government pages could not be read when this was compiled, so
fees are shown as reported, with a reminder to confirm them before travelling. Where
sources disagree on an amount, no amount is shown.
"""

from dataclasses import dataclass, field
from typing import Literal

CHECKED = '2026-12-25'

NOTICE = (
    'Fees and rules change, sometimes at short notice. The amounts below are what the listed sources '
    'reported when we checked. Confirm them with a registered trekking agency or at the counter before you go.'
)

PermitKind = Literal['park', 'conservation', 'trekking', 'local', 'restricted', 'heritage']

KIND_LABELS: dict[str, str] = {
    'park': 'National park',
    'conservation': 'Conservation area',
    'trekking': 'Trekking card',
    'local': 'Local fee',
    'restricted': 'Restricted area',
    'heritage': 'Heritage site',
}

Source = tuple[str, str]

NTB_CLIMATE: Source = ('Nepal Tourism Board: Climate', 'https://ntb.gov.np/plan-your-trip/about-nepal/climate')
DHM_MONSOON: Source = (
    'Department of Hydrology and Meteorology: Monsoon 2025',
    'https://dhm.gov.np/uploads/dhm/climateService/Monsoon_seasonal_2025.pdf',
)


@dataclass(frozen=True)
class Fee:
    who: str
    amount: str


@dataclass(frozen=True)
class Permit:
    slug: str
    name: str
    kind: PermitKind
    summary: str
    where: str
    destinations: tuple[str, ...]
    sources: tuple[Source, ...]
    fees: tuple[Fee, ...] = ()
    fee_note: str = ''
    rules: tuple[str, ...] = ()


PERMITS: tuple[Permit, ...] = (
    Permit(
        slug='acap',
        name='Annapurna Conservation Area Permit (ACAP)',
        kind='conservation',
        summary='Needed to enter the Annapurna Conservation Area, which covers the Annapurna treks, Manang and Mustang.',
        where='Permit counters in Kathmandu and Pokhara, online through NTNC, or through your trekking agency.',
        destinations=('annapurna-region', 'manang', 'mustang'),
        fees=(
            Fee('Foreign visitors', 'NPR 3,000'),
            Fee('SAARC nationals', 'NPR 1,000'),
            Fee('Children under 10', 'Free'),
        ),
        fee_note='Paying online may add a small card charge.',
        sources=(
            ('Careerkyt: ACAP permit fee 2026', 'https://careerkyt.com/trekking-permits/acap-permit/'),
            ('Kei Treks: Annapurna permits 2026', 'https://keitreks.com/prepare/permits'),
            ('Trek with Rohit: ACAP permit 2026', 'https://www.trekwithrohit.com/annapurna/annapurna-conservation-area-permit'),
        ),
    ),
    Permit(
        slug='tims',
        name='TIMS card (Trekkers’ Information Management System)',
        kind='trekking',
        summary='A trekker registration card used on most trekking routes outside the Everest region.',
        where='Through a government-registered trekking agency, together with your licensed guide.',
        destinations=('annapurna-region', 'manang', 'mustang'),
        fees=(Fee('Foreign visitors', 'NPR 2,000'),),
        fee_note='Sources disagree on the rate for SAARC nationals, so ask your agency.',
        rules=(
            'Since 1 April 2023 the card is issued only through registered agencies, not to independent trekkers.',
            'Not used in the Everest region, where the local municipality collects its own fee instead.',
        ),
        sources=(
            ('Careerkyt: TIMS card 2026', 'https://careerkyt.com/trekking-permits/tims-card/'),
            ('Travel Rules Hub: Nepal trekking permits', 'https://travelruleshub.com/nepal/permits/'),
            (
                'Kathmandu Post: Everest region and tourism board dispute (2023)',
                'https://kathmandupost.com/money/2023/04/03/everest-region-nepal-tourism-board-dispute-over-solo-trek-ban-heats-up',
            ),
        ),
    ),
    Permit(
        slug='sagarmatha-national-park',
        name='Sagarmatha National Park entry',
        kind='park',
        summary='Entry to the national park around Everest, which the trail to Namche and Everest Base Camp passes through.',
        where='At the park entry counter on the trail, or through your trekking agency.',
        destinations=('everest-region',),
        fees=(Fee('Foreign visitors', 'NPR 3,000'), Fee('SAARC nationals', 'NPR 1,500')),
        fee_note='Some sources add 13% VAT on top of the park fee.',
        sources=(
            ('Sagarmatha.com: park guide, permits and fees', 'https://sagarmatha.com/sagarmatha-national-park-guide/'),
            ('Everest Thrills: EBC permits and fees 2026/27', 'https://everestthrills.com/travel-guide/everest-base-camp-trek/permits-types'),
        ),
    ),
    Permit(
        slug='khumbu-municipality-fee',
        name='Khumbu Pasang Lhamu Rural Municipality fee',
        kind='local',
        summary='A local entry fee for trekkers in the Everest region. It takes the place of the TIMS card there.',
        where='Collected on the trail near Lukla.',
        destinations=('everest-region',),
        fee_note=(
            'The municipality publishes no fee page, and 2026 sources report amounts between NPR 2,000 and NPR 3,000 '
            'per person. Check the amount at the counter.'
        ),
        sources=(
            ('Sagarmatha.com: park guide, permits and fees', 'https://sagarmatha.com/sagarmatha-national-park-guide/'),
            (
                'Kathmandu Post: Everest region and tourism board dispute (2023)',
                'https://kathmandupost.com/money/2023/04/03/everest-region-nepal-tourism-board-dispute-over-solo-trek-ban-heats-up',
            ),
        ),
    ),
    Permit(
        slug='upper-mustang-rap',
        name='Upper Mustang Restricted Area Permit',
        kind='restricted',
        summary='Needed for Upper Mustang, north of Kagbeni, including Lo Manthang. Lower Mustang (Jomsom, Kagbeni) needs only ACAP.',
        where='Issued by the Department of Immigration through a registered trekking agency.',
        destinations=('mustang',),
        fees=(Fee('Foreign visitors', 'USD 50 per person per day'),),
        fee_note='This daily rate replaced the earlier flat fee of USD 500 for ten days in late 2025. ACAP is needed as well.',
        rules=('Restricted areas need a licensed guide arranged through a registered agency.',),
        sources=(
            ('Travel Himalaya Nepal: Upper Mustang permit 2026', 'https://travelhimalayanepal.com/permits/upper-mustang'),
            ('Himalayan Joy: Upper Mustang permit 2026', 'https://www.himalayanjoy.com/blog/upper-mustang-permit-2026'),
            ('Magical Nepal: Upper Mustang trek permit 2026', 'https://www.magicalnepal.com/travel-guide/upper-mustang/required-permit-upper-mustang-trek/'),
        ),
    ),
    Permit(
        slug='chitwan-national-park',
        name='Chitwan National Park entry',
        kind='park',
        summary='Entry to the park for jungle walks, jeep and canoe trips. Each day inside the park needs its own permit.',
        where='At the park office, or through your lodge or tour operator.',
        destinations=('chitwan',),
        fees=(
            Fee('Foreign visitors', 'NPR 2,000 per day'),
            Fee('SAARC nationals', 'NPR 1,000 per day'),
            Fee('Children under 10', 'Free'),
        ),
        fee_note='Some sources add 13% VAT. Safaris, canoe trips and guides are paid separately.',
        sources=(
            ('Chitwan National Park: tickets', 'https://chitwan-national-park.org/tickets/'),
            ('Amigo Trekking: entrance fees in Nepal 2026/27', 'https://www.amigotrekking.com/blog/entrance-fees-in-nepal/'),
            ('Rhino Lodge: Chitwan entrance fee 2026', 'https://rhinolodge.com.np/blog/chitwan-national-park-entrance-fee/'),
        ),
    ),
    Permit(
        slug='bhaktapur-entry',
        name='Bhaktapur entry fee',
        kind='heritage',
        summary='Bhaktapur charges visitors one ticket for the whole old town, not for single monuments.',
        where='At ticket counters on the roads into the old town.',
        destinations=('bhaktapur',),
        fees=(
            Fee('Foreign visitors', 'NPR 1,800'),
            Fee('SAARC nationals', 'NPR 500'),
            Fee('Children under 10', 'Free'),
        ),
        fee_note='A few sources still list the older NPR 1,500 fee.',
        sources=(
            ('Outdoor Nagarkot: Bhaktapur entry fee 2026', 'https://www.outdoornagarkot.com/bhaktapur-entry-fee'),
            ('HSJ: Bhaktapur Durbar Square visitor guide', 'https://hsj.com.np/blog/bhaktapur-durbar-square-guide'),
        ),
    ),
    Permit(
        slug='patan-durbar-square',
        name='Patan Durbar Square entry',
        kind='heritage',
        summary='The ticket covers the square and the Patan Museum.',
        where='At the ticket counters around the square.',
        destinations=('patan',),
        fees=(Fee('Foreign visitors', 'NPR 1,000'),),
        fee_note='Sources disagree on the rate for SAARC nationals. Nepali citizens enter free.',
        sources=(
            ('The Longest Way Home: Patan Durbar Square', 'https://www.thelongestwayhome.com/travel-guides/nepal/patan/guide-to-patan-durbar-square.html'),
            ('Uncover Nepal: Patan Durbar Square', 'https://uncovernepal.com/insights/patan-durbar-square/'),
        ),
    ),
    Permit(
        slug='kathmandu-durbar-square',
        name='Kathmandu Durbar Square entry',
        kind='heritage',
        summary='Foreign visitors pay an entry fee to walk around Kathmandu Durbar Square (Hanuman Dhoka).',
        where='At the ticket counters at the entrances to the square.',
        destinations=('kathmandu',),
        fee_note='We could not confirm the current amount from a recent source. Check the price at the counter.',
        sources=(
            ('Third Eye Adventure: entrance fees for Kathmandu UNESCO sites', 'https://www.thirdeyeadventure.com/blog/entrance-fees-for-kathmandu-unesco-sites/'),
        ),
    ),
)

PERMITS_BY_SLUG: dict[str, Permit] = {permit.slug: permit for permit in PERMITS}


@dataclass(frozen=True)
class GuideRule:
    text: str
    destinations: tuple[str, ...]
    exceptions: dict[str, str]
    sources: tuple[Source, ...]
    # Shown with the rule where no single destination is in view.
    note: str = ''


GUIDE_RULE = GuideRule(
    text=(
        'Since 1 April 2023 the Nepal Tourism Board requires foreign trekkers in national parks and conservation '
        'areas to trek with a licensed guide arranged through a government-registered agency.'
    ),
    destinations=('annapurna-region', 'everest-region', 'manang', 'mustang'),
    exceptions={
        'everest-region': (
            'The Everest region’s local government rejected the rule in 2023 and said a guide is not mandatory there. '
            'Ask a registered agency about the current position before you go.'
        ),
    },
    sources=(
        ('Al Jazeera: Nepal says trekkers must hire local guides (2023)', 'https://www.aljazeera.com/news/2023/3/8/nepal-says-tourists-trekking-in-himalayas-must-hire-local-guides'),
        ('Kathmandu Post: Nepal ends solo trekking era (2023)', 'https://kathmandupost.com/money/2023/03/14/nepal-ends-solo-trekking-era-everest-region-is-an-exception'),
        ('Lonely Planet: Nepal’s solo-trekking ban', 'https://www.lonelyplanet.com/articles/nepal-solo-trekking-ban'),
    ),
    note=(
        'The Everest region’s local government rejected the rule in 2023. '
        'Restricted areas such as Upper Mustang always need a licensed guide.'
    ),
)


@dataclass(frozen=True)
class Season:
    name: str
    months: tuple[int, ...]
    description: str


# Month ranges follow the NTB climate page (summer May to July, monsoon June to September,
# winter December to February); spring and autumn fill the months either side of the monsoon.
SEASONS: tuple[Season, ...] = (
    Season(
        'Spring',
        (3, 4, 5),
        'One of the two main trekking seasons. Spring is when the rhododendrons bloom.',
    ),
    Season(
        'Monsoon',
        (6, 7, 8, 9),
        'About 80% of Nepal’s rain falls from June to September. Manang and Mustang lie in the rain shadow and stay mostly dry.',
    ),
    Season(
        'Autumn',
        (10, 11),
        'The other main trekking season. The clearest skies come after the monsoon, in October and November.',
    ),
    Season(
        'Winter',
        (12, 1, 2),
        'Cold in the mountains, with temperatures below zero, but often with bright sun and clear views.',
    ),
)

SEASON_INTRO = (
    'Nepal can be visited all year. Temperatures drop about 6°C for every 1,000 m you climb, '
    'so the same month can feel very different in Chitwan and in the mountains.'
)

MONSOON_MONTHS = (6, 7, 8, 9)
RAIN_SHADOW = ('manang', 'mustang')

# Months each destination's own "best time" text names as popular (see the explore catalog).
POPULAR_MONTHS: dict[str, tuple[int, ...]] = {
    **{slug: (3, 4, 5, 10, 11) for slug in (
        'kathmandu', 'patan', 'bhaktapur', 'kirtipur', 'bandipur', 'pokhara',
        'annapurna-region', 'everest-region', 'manang',
    )},
    'nagarkot': (10, 11, 12),
    'dhulikhel': (10, 11, 12),
    'chitwan': (10, 11, 12, 1, 2, 3),
    'lumbini': (10, 11, 12, 1, 2, 3),
    'mustang': (3, 4, 5, 6, 7, 8, 9, 10, 11),
}


@dataclass(frozen=True)
class ClimateFigures:
    """Average temperatures (°C) and rainfall (mm) from the NTB climate table."""

    summer_max: float
    summer_min: float
    summer_rain: float
    winter_max: float
    winter_min: float
    winter_rain: float


CLIMATE: dict[str, ClimateFigures] = {
    'kathmandu': ClimateFigures(28.1, 19.5, 312, 19.3, 3.0, 15.4),
    'pokhara': ClimateFigures(29.7, 21.3, 829.7, 20.3, 7.7, 26.3),
    'chitwan': ClimateFigures(33.0, 25.3, 404.0, 24.1, 8.3, 13.8),
}

# Extra season notes, each taken from the NTB climate page.
SEASON_NOTES: dict[str, str] = {
    'chitwan': 'In the Terai, summer temperatures pass 40°C, while winters are mild.',
    'lumbini': 'In the Terai, summer temperatures pass 40°C, while winters are mild.',
    'manang': 'Manang lies in the rain shadow behind the mountains and stays mostly dry in the monsoon.',
    'mustang': 'Mustang gets less than 300 mm of rain a year, against 3,345 mm in Pokhara.',
    'pokhara': 'Pokhara is one of the wettest places in Nepal, with about 3,345 mm of rain a year.',
}


@dataclass(frozen=True)
class MonthInfo:
    month: int
    popular: bool
    monsoon: bool
    dry_in_monsoon: bool = False


@dataclass(frozen=True)
class DestinationSeason:
    months: tuple[MonthInfo, ...]
    note: str = ''
    climate: ClimateFigures | None = None
    sources: tuple[Source, ...] = field(default=(NTB_CLIMATE, DHM_MONSOON))


def season_for(slug: str) -> DestinationSeason:
    popular = set(POPULAR_MONTHS.get(slug, ()))
    dry = slug in RAIN_SHADOW
    months = tuple(
        MonthInfo(month, month in popular, month in MONSOON_MONTHS, dry and month in MONSOON_MONTHS) for month in range(1, 13)
    )
    return DestinationSeason(months=months, note=SEASON_NOTES.get(slug, ''), climate=CLIMATE.get(slug))
