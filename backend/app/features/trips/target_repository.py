"""Looks up what a plan item points to: static catalogs for places, the database for listings.

Guides and vehicles follow the same visibility rules as their public pages, so a plan never
shows a provider or vehicle that the rest of the site hides.
"""

from sqlalchemy.orm import Session

from app.features.cultures.catalog import BY_SLUG as COMMUNITIES
from app.features.explore.food import DISHES_BY_SLUG
from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.providers.repository import ProviderRepository
from app.features.rentals.repository import VehicleRepository
from app.features.rentals.service import is_public as vehicle_is_public
from app.features.stays.catalog import KIND_LABELS as STAY_KIND_LABELS, STAYS_BY_SLUG
from app.features.trips.ports import PlanTarget

PROVIDER_LABELS = {
    'guide': 'Local guide',
    'sherpa': 'Sherpa',
    'trekking_guide': 'Trekking guide',
    'porter': 'Porter',
    'driver': 'Driver',
}


class CatalogPlanTargets:
    def __init__(self, db: Session):
        self.destinations = StaticDestinationCatalog()
        self.providers = ProviderRepository(db)
        self.vehicles = VehicleRepository(db)

    def resolve(self, kind: str, ref: str) -> PlanTarget | None:
        lookup = getattr(self, f'_{kind}', None)
        return lookup(ref) if lookup is not None else None

    def _destination(self, ref: str) -> PlanTarget | None:
        destination = self.destinations.get(ref)
        if destination is None:
            return None
        return PlanTarget('destination', ref, destination.name, destination.region, destination.slug)

    def _stay(self, ref: str) -> PlanTarget | None:
        stay = STAYS_BY_SLUG.get(ref)
        if stay is None:
            return None
        subtitle = f'{STAY_KIND_LABELS.get(stay.kind, "Stay")} · {stay.area}'
        return PlanTarget('stay', ref, stay.name, subtitle, stay.destination, stay.photo)

    def _culture(self, ref: str) -> PlanTarget | None:
        community = COMMUNITIES.get(ref)
        if community is None:
            return None
        place = community.destinations[0] if community.destinations else ''
        return PlanTarget('culture', ref, f'{community.name} culture', community.tagline, place, community.photo)

    def _food(self, ref: str) -> PlanTarget | None:
        dish = DISHES_BY_SLUG.get(ref)
        if dish is None:
            return None
        return PlanTarget('food', ref, dish.name, dish.where_note, '', dish.photo)

    def _guide(self, ref: str) -> PlanTarget | None:
        if not ref.isdigit():
            return None
        provider = self.providers.get_by_id(int(ref), approved_only=True)
        if provider is None or provider.user is None or not provider.user.is_active:
            return None
        category = getattr(provider.category, 'value', provider.category)
        place = provider.destinations[0] if provider.destinations else ''
        return PlanTarget('guide', ref, provider.full_name, PROVIDER_LABELS.get(category, 'Local guide'), place)

    def _vehicle(self, ref: str) -> PlanTarget | None:
        if not ref.isdigit():
            return None
        vehicle = self.vehicles.get(int(ref))
        if vehicle is None or not vehicle_is_public(vehicle):
            return None
        return PlanTarget('vehicle', ref, vehicle.title, f'Pick up: {vehicle.pickup_area}', vehicle.destination_slug)
