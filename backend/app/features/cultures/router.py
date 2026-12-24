"""HTTP adapter for Nepal's communities and their traditional dress (mounted at /cultures)."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.errors import ApplicationError
from app.features.cultures.catalog import WORN_TODAY, ZONE_LABELS, Community
from app.features.cultures.schemas import CommunityResponse, FestivalResponse, GarmentResponse, PlaceRef, SourceResponse
from app.features.cultures.service import CultureService
from app.features.cultures.wiring import get_culture_service
from app.features.explore.static_catalog import StaticDestinationCatalog

router = APIRouter()
_destinations = StaticDestinationCatalog()


def _present(item: Community) -> CommunityResponse:
    return CommunityResponse(
        slug=item.slug,
        zone=item.zone,
        zone_label=ZONE_LABELS[item.zone],
        name=item.name,
        self_name=item.self_name,
        tagline=item.tagline,
        intro=item.intro,
        homeland=item.homeland,
        language=item.language,
        women=[GarmentResponse(name=g.name, description=g.description) for g in item.women],
        men=[GarmentResponse(name=g.name, description=g.description) for g in item.men],
        ornaments=item.ornaments,
        worn_today=WORN_TODAY,
        festivals=[FestivalResponse(name=f.name, when=f.when, description=f.description) for f in item.festivals],
        arts=list(item.arts),
        destinations=[PlaceRef(slug=slug, name=_destinations.get(slug).name) for slug in item.destinations],
        meet_note=item.meet_note,
        food_category=item.food_category,
        photo=item.photo,
        gallery=list(item.gallery),
        sources=[SourceResponse(label=label, url=url) for label, url in item.sources],
    )


@router.get('', response_model=list[CommunityResponse])
def list_communities(
    destination: str | None = Query(default=None, max_length=80),
    service: CultureService = Depends(get_culture_service),
) -> list[CommunityResponse]:
    try:
        return [_present(item) for item in service.communities(destination=destination)]
    except ApplicationError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.get('/{slug}', response_model=CommunityResponse)
def get_community(slug: str, service: CultureService = Depends(get_culture_service)) -> CommunityResponse:
    try:
        return _present(service.community(slug))
    except ApplicationError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from error
