"""Safety and emergency facts for travelers in Nepal.

Every point comes from the official page listed with it, as read on CHECKED. Numbers and
posts are copied as published by Nepal Police. Medicine doses are left to doctors on purpose.
"""

from dataclasses import dataclass

from app.features.travel_info.catalog import Source

CHECKED = '2026-12-27'

NOTICE = (
    'General safety information, not medical advice. In an emergency call for help first. '
    'Phone numbers are as published by Nepal Police and the UK government when we checked.'
)

NEPAL_POLICE: Source = ('Nepal Police: Tourist Police', 'https://nepalpolice.gov.np/tourist-police')
UK_HELP: Source = ('UK government: Getting help in Nepal', 'https://www.gov.uk/foreign-travel-advice/nepal/getting-help')
UK_SAFETY: Source = ('UK government: Nepal safety and security', 'https://www.gov.uk/foreign-travel-advice/nepal/safety-and-security')
NTB_MOUNTAINS: Source = ('Nepal Tourism Board: Safety in the mountains', 'https://ntb.gov.np/plan-your-trip/before-you-come/safety-in-the-mountains')
CDC_ALTITUDE: Source = (
    'CDC Yellow Book: High-altitude travel and altitude illness',
    'https://www.cdc.gov/yellow-book/hcp/environmental-hazards-risks/high-altitude-travel-and-altitude-illness.html',
)


@dataclass(frozen=True)
class Phone:
    label: str
    number: str  # as people dial it inside Nepal
    tel: str  # for tel: links
    note: str = ''


@dataclass(frozen=True)
class Section:
    slug: str
    title: str
    points: tuple[str, ...]
    sources: tuple[Source, ...]
    # Points that need acting on at once, shown as a warning.
    warnings: tuple[str, ...] = ()
    warning_title: str = ''


@dataclass(frozen=True)
class Post:
    place: str
    phone: Phone | None = None
    temporary: bool = False


@dataclass(frozen=True)
class AidPost:
    name: str
    altitude_m: int
    note: str


@dataclass(frozen=True)
class LocalSafety:
    slug: str
    posts: tuple[Post, ...]
    high_altitude: bool
    aid_post: AidPost | None
    note: str = ''


EMERGENCY_NUMBERS: tuple[Phone, ...] = (
    Phone('Tourist Police', '1144', '1144', 'Toll free. Officers speak good English. Help for visitors anywhere in Nepal.'),
    Phone('Police', '100', '100'),
    Phone('Ambulance', '102', '102'),
    Phone('Fire', '101', '101'),
    Phone('Traffic police', '103', '103'),
)
EMERGENCY_SOURCES: tuple[Source, ...] = (NEPAL_POLICE, UK_HELP)

TOURIST_POLICE_OFFICE = Phone(
    'Tourist Police head office, Bhrikutimandap, Kathmandu',
    '01-5347041',
    '+97715347041',
    'Inside the Nepal Tourism Board building. Email policetourist@nepalpolice.gov.np',
)

HRA_OFFICE = Phone('Himalayan Rescue Association, Lazimpat, Kathmandu', '01-4440292', '+97714440292')

PHERICHE = AidPost('HRA aid post, Pheriche', 4250, 'On the way to Everest Base Camp. Volunteer doctors in spring and autumn.')
MANANG = AidPost('HRA aid post, Manang', 3550, 'Before the Thorong La pass. Volunteer doctors in spring and autumn.')

SECTIONS: tuple[Section, ...] = (
    Section(
        slug='altitude',
        title='Altitude sickness',
        points=(
            'Above 2,500 m, feeling unwell may be altitude sickness (AMS) until proven otherwise.',
            'Early signs: headache, loss of appetite, nausea, tiredness after little effort, dizziness.',
            'With early signs, don’t go higher. Rest and drink fluids, not alcohol. Go on only when the symptoms have fully gone.',
            'Never go up to sleep higher while you have symptoms. If they get worse, go down, with someone.',
            'Going down 300 m or more usually helps quickly.',
            'Climb slowly: above 2,500–3,000 m, sleep no more than 300–500 m higher than the night before.',
            'Plan an extra night to acclimatise for every 1,000 m you climb.',
            'Avoid going from low ground to sleeping above 2,750 m in one day, for example by flying straight to a high airstrip.',
            'Avoid alcohol for the first 48 hours at altitude, and drink plenty of clean water.',
            'Ask a doctor before your trip about medicine to prevent or treat altitude sickness.',
        ),
        warning_title='Go down now if you notice',
        warnings=(
            'A severe headache, or vomiting',
            'Walking unsteadily, as if drunk',
            'Confusion, drowsiness or acting strangely',
            'Breathlessness while resting, a wet cough or chest tightness',
            'Severe tiredness',
        ),
        sources=(NTB_MOUNTAINS, CDC_ALTITUDE),
    ),
    Section(
        slug='trekking',
        title='Trekking safely',
        points=(
            'Do not trek alone. Independent trekkers must use a licensed local guide or porter in national parks and protected areas.',
            'You need a valid permit and a TIMS card to enter the main trekking regions. See permits and fees.',
            'Be wary of trekking deals that look very cheap. Some guides take people up too fast and then call expensive helicopter rescues.',
            'Hazards exist all year, especially above 3,000 m: sudden storms, avalanches, landslides, rockfall, floods, crevasses and strong sun.',
            'Check the weather forecast, carry warm and waterproof clothing, and use sunscreen of SPF 20 or more.',
            'Mobile coverage is limited in remote areas, including long stretches of the Annapurna Circuit.',
        ),
        sources=(UK_SAFETY,),
    ),
    Section(
        slug='insurance',
        title='Insurance and rescue',
        points=(
            'Make sure your travel insurance covers mountain rescue and helicopter costs before you trek.',
            'If something serious happens, contact your insurer and your travel provider as well as the local emergency services.',
            'Help is slow to reach remote areas after an earthquake or a landslide.',
        ),
        sources=(UK_SAFETY, UK_HELP),
    ),
    Section(
        slug='monsoon',
        title='Monsoon, roads and flights',
        points=(
            'In the monsoon, normally June to October, floods and landslides can close roads and cut villages off for days.',
            'Road conditions are poor, especially in the monsoon and in the mountains. Allow spare days.',
            'The UK lists every Nepali airline on its Air Safety List: none currently meets international safety standards.',
        ),
        sources=(UK_SAFETY,),
    ),
)

HIGH_ALTITUDE_NOTE = 'Trekking routes here go above 2,500 m, where altitude sickness is a real risk.'

LOCAL: dict[str, LocalSafety] = {
    'kathmandu': LocalSafety(
        'kathmandu',
        posts=(
            Post('Thamel', Phone('Tourist Police, Thamel', '9851289453', '+9779851289453')),
            Post('Basantapur (Durbar Square)', Phone('Tourist Police, Basantapur', '9851289454', '+9779851289454')),
            Post('Bhrikutimandap (head office)', Phone('Tourist Police, Bhrikutimandap', '9851289445', '+9779851289445')),
            Post('Pashupati', Phone('Tourist Police, Pashupati', '9851289446', '+9779851289446')),
            Post('Bouddha', Phone('Tourist Police, Bouddha', '9851289451', '+9779851289451')),
            Post('Swoyambhu', Phone('Tourist Police, Swoyambhu', '9851289452', '+9779851289452')),
            Post('Airport', Phone('Tourist Police, Airport', '9851289450', '+9779851289450')),
        ),
        high_altitude=False,
        aid_post=None,
    ),
    'patan': LocalSafety('patan', (Post('Patan', Phone('Tourist Police, Patan', '9851289449', '+9779851289449')),), False, None),
    'bhaktapur': LocalSafety('bhaktapur', (Post('Bhaktapur', Phone('Tourist Police, Bhaktapur', '9851289448', '+9779851289448')),), False, None),
    'nagarkot': LocalSafety('nagarkot', (Post('Nagarkot', Phone('Tourist Police, Nagarkot', '9851289447', '+9779851289447')),), False, None),
    'pokhara': LocalSafety(
        'pokhara',
        (Post('Pokhara', Phone('Tourist Police, Pokhara', '061-462761', '+97761462761', 'Mobile 9856082761')),),
        False,
        None,
    ),
    'annapurna-region': LocalSafety(
        'annapurna-region',
        posts=(
            Post('Pokhara', Phone('Tourist Police, Pokhara', '061-462761', '+97761462761', 'Mobile 9856082761')),
            Post('Ghorepani'),
            Post('Ghandruk'),
            Post('Birethanti'),
            Post('Dhampus'),
        ),
        high_altitude=True,
        aid_post=MANANG,
        note='The Manang aid post is on the Annapurna Circuit.',
    ),
    'manang': LocalSafety('manang', (Post('Chame'), Post('Dharapani')), True, MANANG),
    'mustang': LocalSafety('mustang', (Post('Jomsom'),), True, None),
    'everest-region': LocalSafety(
        'everest-region',
        posts=(
            Post('Lukla', Phone('Tourist Police, Lukla', '9852821304', '+9779852821304')),
            Post('Namche Bazar', temporary=True),
        ),
        high_altitude=True,
        aid_post=PHERICHE,
        note='HRA also runs a seasonal clinic at Everest Base Camp (5,350 m).',
    ),
    'chitwan': LocalSafety(
        'chitwan',
        (Post('Sauraha', Phone('Tourist Police, Sauraha', '9844208699', '+9779844208699')), Post('Patihani')),
        False,
        None,
    ),
    'lumbini': LocalSafety('lumbini', (Post('Lumbini'),), False, None),
    'bandipur': LocalSafety('bandipur', (Post('Bandipur', temporary=True),), False, None),
}
LOCAL_SOURCES: tuple[Source, ...] = (NEPAL_POLICE, NTB_MOUNTAINS)


def local_for(slug: str) -> LocalSafety:
    return LOCAL.get(slug, LocalSafety(slug, (), False, None))
