"""Trek routes shown on destination pages, stage by stage.

Altitudes come from Wikipedia (Khangsar, Tilicho Lake, Thorong La) or the lodge
operator's own pages (Chame, Manang). Where sources only agree roughly, the stage
says "about"; where no reliable figure was found, ``altitude_m`` is None and the
UI shows nothing. No walking times, fees or costs: they vary and change.

Trail notes that report events carry their source and date, so travelers can see
how current they are.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteStage:
    name: str
    note: str
    altitude_m: int | None = None
    approximate: bool = False
    place_slug: str = ''
    destination: str = ''
    side_trip: bool = False
    sleep: bool = True


@dataclass(frozen=True)
class RouteNoteSource:
    label: str
    url: str
    date: str = ''


@dataclass(frozen=True)
class RouteNote:
    title: str
    text: str
    sources: tuple[RouteNoteSource, ...] = ()


@dataclass(frozen=True)
class TrekRoute:
    slug: str
    name: str
    summary: str
    destinations: tuple[str, ...]
    stages: tuple[RouteStage, ...]
    notes: tuple[RouteNote, ...]


ANNAPURNA_CIRCUIT_UPPER = TrekRoute(
    slug='annapurna-circuit-tilicho-thorong-la',
    name='Annapurna Circuit: Manang, Tilicho Lake and the Thorong La',
    summary=(
        'The upper half of the Annapurna Circuit climbs the Marsyangdi valley to Manang, with an optional side '
        'trek to Tilicho Lake, then crosses the Thorong La and comes down to Muktinath and Jomsom in Mustang.'
    ),
    destinations=('manang', 'mustang', 'annapurna-region'),
    stages=(
        RouteStage(
            'Chame', 'District headquarters of Manang, with lodges and the last bank and shops for a while.',
            2670, approximate=True, destination='manang',
        ),
        RouteStage(
            'Pisang', 'Upper and Lower Pisang face Annapurna II. Lodges in both.',
            place_slug='pisang', destination='manang',
        ),
        RouteStage(
            'Manang village', 'Stay two nights: walk up high on the rest day, sleep low.',
            3540, approximate=True, place_slug='manang-village', destination='manang',
        ),
        RouteStage(
            'Khangsar', 'Old stone village on the side trail to Tilicho.',
            3756, place_slug='khangsar', destination='manang', side_trip=True,
        ),
        RouteStage(
            'Shree Kharka', 'Seasonal lodges. The next stretch crosses landslide slopes: go early and with a guide.',
            4050, approximate=True, destination='manang', side_trip=True,
        ),
        RouteStage(
            'Tilicho Base Camp', 'A few lodges, the last place to sleep below the lake.',
            4150, approximate=True, destination='manang', side_trip=True,
        ),
        RouteStage(
            'Tilicho Lake', 'Climb early in the morning, then walk back down to base camp or beyond.',
            4919, place_slug='tilicho-lake', destination='manang', side_trip=True, sleep=False,
        ),
        RouteStage(
            'Yak Kharka', 'Back on the main Circuit trail, lodges in open yak pastures.',
            destination='manang',
        ),
        RouteStage(
            'Thorong Phedi or High Camp', 'Basic lodges below the pass. Sleep here and start before dawn.',
            place_slug='thorong-la', destination='manang',
        ),
        RouteStage(
            'Thorong La', 'The high point of the Circuit. Cross early, before the wind picks up.',
            5416, place_slug='thorong-la', destination='manang', sleep=False,
        ),
        RouteStage(
            'Muktinath (Ranipauwa)', 'A long descent to the temple and the lodges of Ranipauwa.',
            place_slug='muktinath', destination='mustang',
        ),
        RouteStage(
            'Jomsom', 'Road and flights to Pokhara, or keep walking down the Kali Gandaki.',
            place_slug='jomsom', destination='mustang',
        ),
    ),
    notes=(
        RouteNote(
            'Permits and guides',
            'You need an Annapurna Conservation Area permit. Since April 2023 Nepal Tourism Board rules have '
            'required foreign trekkers in protected areas, including the Annapurna region, to trek with a '
            'licensed guide. Check the current rules with the Nepal Tourism Board or a registered agency.',
            (
                RouteNoteSource(
                    'Lonely Planet', 'https://www.lonelyplanet.com/articles/nepal-solo-trekking-ban',
                ),
            ),
        ),
        RouteNote(
            'Altitude',
            'Go up slowly and take the rest day in Manang. Headache, nausea or breathlessness at rest can be '
            'signs of altitude sickness: stop climbing, and go down if they get worse.',
        ),
        RouteNote(
            'Snow closures',
            'Snow can close Tilicho Lake and the Thorong La in any season. In late September 2026 the Manang '
            'District Administration Office stopped trekking to Tilicho Lake, the Thorong La and other high '
            'routes for three days after heavy snow; the Thorong La route reopened about two weeks later. '
            'Ask in Manang before you go up.',
            (
                RouteNoteSource(
                    'Ekantipur',
                    'https://ekantipur.com/gandaki-pradesh/2026/09/25/en/snowfall-in-upper-manang-trekking-suspended-for-three-days-10-46.html',
                    '2026-09-25',
                ),
                RouteNoteSource(
                    'Ekantipur',
                    'https://ekantipur.com/gandaki-pradesh/2026/10/08/en/annapurna-circuit-trek-opens-after-two-weeks-36-03.html',
                    '2026-10-08',
                ),
            ),
        ),
    ),
)

TREK_ROUTES: tuple[TrekRoute, ...] = (ANNAPURNA_CIRCUIT_UPPER,)


def routes_for(destination_slug: str) -> list[TrekRoute]:
    return [route for route in TREK_ROUTES if destination_slug in route.destinations]
