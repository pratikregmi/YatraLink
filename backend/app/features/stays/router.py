"""Read-only guide to places to stay, by destination.

Static, sourced data like the explore catalog. YatraLink takes no bookings for these
stays; the response carries the notice the UI shows next to them.
"""

from fastapi import APIRouter, Query

from app.features.explore.catalog import DESTINATIONS, DESTINATIONS_BY_SLUG
from app.features.explore.locations import DESTINATION_SEARCH_AREAS
from app.features.explore.schemas import LocationResponse
from app.features.stays.catalog import KIND_LABELS, NOTICE, STAY_AREAS, STAYS, Source, Stay, StayArea
from app.features.stays.schemas import (
    RecognitionResponse,
    StayAreaResponse,
    StayDestinationCountResponse,
    StayDestinationResponse,
    StayGuideResponse,
    StayKindResponse,
    StayResponse,
    StaySourceResponse,
)

router = APIRouter()


def _normalize(text: str) -> str:
    return ' '.join(text.lower().replace('-', ' ').replace('’', "'").split())


def _destination(slug: str) -> StayDestinationResponse:
    return StayDestinationResponse(slug=slug, name=DESTINATIONS_BY_SLUG[slug].name)


def _source(source: Source) -> StaySourceResponse:
    return StaySourceResponse(label=source.label, url=source.url, date=source.date)


def _maps_query(name: str, destination_slug: str) -> str:
    return f'{name}, {DESTINATION_SEARCH_AREAS.get(destination_slug, "Nepal")}'


def _stay(stay: Stay) -> StayResponse:
    return StayResponse(
        slug=stay.slug,
        name=stay.name,
        kind=stay.kind,
        kind_label=KIND_LABELS[stay.kind],
        destination=_destination(stay.destination),
        area=stay.area,
        description=stay.description,
        website=stay.website,
        location=LocationResponse(lat=stay.location[0], lng=stay.location[1], precision='point') if stay.location else None,
        maps_query=_maps_query(stay.maps_name or stay.name, stay.destination),
        place_slug=stay.place_slug,
        altitude_m=stay.altitude_m,
        former_name=stay.former_name,
        photo=stay.photo,
        recognitions=[
            RecognitionResponse(
                title=item.title, detail=item.detail, year=item.year, sources=[_source(source) for source in item.sources]
            )
            for item in stay.recognitions
        ],
        sources=[_source(source) for source in stay.sources],
    )


def _area(area: StayArea) -> StayAreaResponse:
    return StayAreaResponse(
        destination=_destination(area.destination),
        name=area.name,
        description=area.description,
        good_for=area.good_for,
        place_slug=area.place_slug,
        trek_stop=area.trek_stop,
        maps_query=_maps_query(f'{"lodges" if area.trek_stop else "hotels"} in {area.name.split(",")[0]}', area.destination),
    )


def _matches(stay: Stay, needle: str) -> bool:
    destination = DESTINATIONS_BY_SLUG[stay.destination]
    haystack = [
        stay.name, stay.area, stay.former_name, KIND_LABELS[stay.kind], destination.name, *destination.aliases,
        *(place.name for place in destination.places if place.slug == stay.place_slug),
    ]
    normalized = [_normalize(text) for text in haystack if text]
    return all(any(word in text for text in normalized) for word in needle.split())


def _rank(stay: Stay) -> tuple[int, int]:
    # Stays with a published recognition first, then catalog order.
    return (0 if stay.recognitions else 1, STAYS.index(stay))


@router.get('', response_model=StayGuideResponse)
def stay_guide(
    destination: str | None = Query(default=None, max_length=60),
    kind: str | None = Query(default=None, max_length=20),
    q: str | None = Query(default=None, max_length=100),
) -> StayGuideResponse:
    needle = _normalize(q) if q and q.strip() else ''
    in_scope = [
        stay for stay in STAYS if (not destination or stay.destination == destination) and (not needle or _matches(stay, needle))
    ]
    stays = sorted((stay for stay in in_scope if not kind or stay.kind == kind), key=_rank)
    area_destinations = {destination} if destination else {stay.destination for stay in in_scope} if needle else set()
    return StayGuideResponse(
        notice=NOTICE,
        kinds=[
            StayKindResponse(key=key, label=label, count=sum(1 for stay in in_scope if stay.kind == key))
            for key, label in KIND_LABELS.items()
        ],
        destinations=[
            StayDestinationCountResponse(
                slug=item.slug, name=item.name, kind=item.kind, count=sum(1 for stay in STAYS if stay.destination == item.slug)
            )
            for item in DESTINATIONS
        ],
        stays=[_stay(stay) for stay in stays],
        areas=[_area(area) for area in STAY_AREAS if area.destination in area_destinations],
    )
