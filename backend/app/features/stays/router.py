"""HTTP adapter for the stays guide. YatraOne takes no bookings for these stays; the
response carries the notice the UI shows next to them."""

from fastapi import APIRouter, Depends, Query

from app.features.explore.schemas import LocationResponse
from app.features.stays.catalog import Source, Stay, StayArea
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
from app.features.stays.service import StayService
from app.features.stays.wiring import get_stay_service

router = APIRouter()


def _destination(service: StayService, slug: str) -> StayDestinationResponse:
    return StayDestinationResponse(slug=slug, name=service.destination(slug).name)


def _source(source: Source) -> StaySourceResponse:
    return StaySourceResponse(label=source.label, url=source.url, date=source.date)


def _stay(service: StayService, stay: Stay) -> StayResponse:
    return StayResponse(
        slug=stay.slug,
        name=stay.name,
        kind=stay.kind,
        kind_label=service.kind_label(stay.kind),
        destination=_destination(service, stay.destination),
        area=stay.area,
        description=stay.description,
        website=stay.website,
        location=LocationResponse(lat=stay.location[0], lng=stay.location[1], precision='point') if stay.location else None,
        maps_query=service.maps_query(stay.maps_name or stay.name, stay.destination),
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


def _area(service: StayService, area: StayArea) -> StayAreaResponse:
    return StayAreaResponse(
        destination=_destination(service, area.destination),
        name=area.name,
        description=area.description,
        good_for=area.good_for,
        place_slug=area.place_slug,
        trek_stop=area.trek_stop,
        maps_query=service.maps_query(f'{"lodges" if area.trek_stop else "hotels"} in {area.name.split(",")[0]}', area.destination),
    )


@router.get('', response_model=StayGuideResponse)
def stay_guide(
    destination: str | None = Query(default=None, max_length=60),
    kind: str | None = Query(default=None, max_length=20),
    q: str | None = Query(default=None, max_length=100),
    service: StayService = Depends(get_stay_service),
) -> StayGuideResponse:
    result = service.find(destination=destination, kind=kind, query=q)
    return StayGuideResponse(
        notice=result.notice,
        kinds=[StayKindResponse(key=key, label=label, count=count) for key, label, count in result.kind_counts],
        destinations=[
            StayDestinationCountResponse(slug=item.slug, name=item.name, kind=item.kind, count=count)
            for item, count in result.destination_counts
        ],
        stays=[_stay(service, stay) for stay in result.stays],
        areas=[_area(service, area) for area in result.areas],
    )
