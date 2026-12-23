"""Ride fare figures for the "Get a ride" estimate, each with its source.

Pathao does not publish a rate card for Nepal; its app shows the exact fare before
booking. So the estimate uses only published figures, and says what each one is:

- Bike: Pathao's own statement that typical rides average about Rs 25 per km
  (reported by ShareSansar and Kalopati, August 2026).
- Car: no Pathao figure has been published. The only published number is the
  government's draft cap of Rs 55 per km with a Rs 110 minimum (draft Digital
  Mobility Service Operation Standards, April 2026, not yet law). It is shown as
  "up to", the most a ride could cost under those rules, never as a typical fare.

Update these when Pathao or the government publishes new figures.
"""

from dataclasses import dataclass
from typing import Literal

from app.features.explore.locations import DESTINATION_MAPS, PLACE_LOCATIONS, Location

RideMode = Literal['bike', 'car']
RateBasis = Literal['average', 'cap']


@dataclass(frozen=True)
class FareSource:
    label: str
    url: str
    published: str  # ISO date of the article or page update


@dataclass(frozen=True)
class RideRate:
    mode: RideMode
    label: str
    per_km: int
    minimum_fare: int | None
    basis: RateBasis
    basis_note: str
    sources: tuple[FareSource, ...]


RIDE_RATES: tuple[RideRate, ...] = (
    RideRate(
        mode='bike',
        label='Motorcycle',
        per_km=25,
        minimum_fare=None,
        basis='average',
        basis_note='Pathao says typical bike rides average about Rs 25 per km (August 2026).',
        sources=(
            FareSource(
                'ShareSansar: Pathao backs fair rider earnings',
                'https://www.sharesansar.com/newsdetail/pathao-backs-fair-rider-earnings-calls-for-common-fare-rules-2026-08-23',
                '2026-08-23',
            ),
            FareSource(
                'Kalopati: "We are ready to ensure proper income for riders": Pathao',
                'https://english.kalopati.com/news/99176',
                '2026-08-21',
            ),
        ),
    ),
    RideRate(
        mode='car',
        label='Car (taxi)',
        per_km=55,
        minimum_fare=110,
        basis='cap',
        basis_note=(
            'Pathao has not published a car rate. This is the most a car ride could cost under the '
            'government’s draft fare rules (Rs 55 per km, Rs 110 minimum, not yet law), so most fares are lower.'
        ),
        sources=(
            FareSource(
                'PriceNepal: ride app fares and the draft fare rules',
                'https://www.pricenepal.com/uber-vs-pathao-vs-indrive-nepal-2026/',
                '2026-12-14',
            ),
        ),
    ),
)

# Roads wind, so a ride is longer than the straight line between two pins.
# 1.3 is a common rule of thumb for city roads; the UI says the distance is approximate.
ROAD_FACTOR = 1.3

# Past this road distance a per-km city average says little, so no fare is shown.
MAX_ESTIMATE_KM = 40


@dataclass(frozen=True)
class StartingPoint:
    slug: str
    name: str
    location: Location


# Tribhuvan International Airport (VNKT): openAIP and the Nepal AIP aerodrome reference point.
_KATHMANDU_AIRPORT = Location(27.6966, 85.3591, 'point')

STARTING_POINTS: tuple[StartingPoint, ...] = (
    StartingPoint('thamel', 'Thamel, Kathmandu', PLACE_LOCATIONS['thamel']),
    StartingPoint('kathmandu-airport', 'Kathmandu airport (TIA)', _KATHMANDU_AIRPORT),
    StartingPoint('pokhara', 'Pokhara city centre', DESTINATION_MAPS['pokhara'].location),
    StartingPoint('sauraha', 'Sauraha, Chitwan', PLACE_LOCATIONS['sauraha']),
)

# Destinations no city ride reaches, with what travelers do instead.
NO_RIDE_DESTINATIONS: dict[str, str] = {
    'everest-region': (
        'No roads reach the Everest trails. Most trekkers fly from Kathmandu or Ramechhap to Lukla '
        'and walk from there.'
    ),
    'annapurna-region': (
        'City rides don’t go to the trails. Get to Pokhara first; buses and jeeps run on to trailheads '
        'such as Nayapul.'
    ),
    'manang': (
        'City rides don’t reach Manang. Jeeps run up the Marsyangdi valley road from Besisahar through '
        'Chame; many trekkers walk.'
    ),
    'mustang': (
        'City rides don’t reach Mustang. Fly from Pokhara to Jomsom, or take a bus or jeep up the Kali '
        'Gandaki valley road from Pokhara.'
    ),
}


@dataclass(frozen=True)
class ProviderLinks:
    name: str
    website: str
    bike_page: str
    car_page: str
    android_app: str
    ios_app: str


# Links as published on Pathao Nepal's own site (pathao.com/np). Rides are booked in the app.
PATHAO = ProviderLinks(
    name='Pathao',
    website='https://pathao.com/np/',
    bike_page='https://pathao.com/np/bike/',
    car_page='https://pathao.com/np/car/',
    android_app='https://pathao.go.link/android',
    ios_app='https://pathao.go.link/ios',
)
