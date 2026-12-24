"""HTTP adapter for the explore catalog (destinations, places, food)."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.errors import ApplicationError
from app.features.explore.catalog import Destination, Place
from app.features.explore.food import Dish
from app.features.explore.locations import Location
from app.features.explore.routes import TrekRoute
from app.features.explore.schemas import (
    DestinationDetailResponse,
    DishDestinationResponse,
    DishResponse,
    FoodCategoryResponse,
    FoodGuideResponse,
    HighlightResponse,
    DestinationSummaryResponse,
    LocationResponse,
    PlaceResponse,
    RouteNoteResponse,
    RouteNoteSourceResponse,
    RouteStageResponse,
    TrekRouteResponse,
)
from app.features.explore.service import DestinationMatch, ExploreService
from app.features.explore.static_catalog import StaticDestinationCatalog, StaticFoodCatalog
from app.features.explore.wiring import get_explore_service

router = APIRouter()

# Presentation helpers read names and map queries straight from the catalog adapter.
_catalog = StaticDestinationCatalog()
_food = StaticFoodCatalog()


def _location(location: Location | None) -> LocationResponse | None:
    if location is None:
        return None
    return LocationResponse(lat=location.lat, lng=location.lng, precision=location.precision)


def _place(place: Place, destination: Destination) -> PlaceResponse:
    return PlaceResponse(
        slug=place.slug,
        name=place.name,
        kind=place.kind,
        description=place.description,
        location=_location(_catalog.place_location(place.slug)),
        maps_query=_catalog.place_maps_query(destination, place),
    )


def _summary(match: DestinationMatch) -> DestinationSummaryResponse:
    destination, matched = match.destination, match.matched_places
    return DestinationSummaryResponse(
        slug=destination.slug,
        name=destination.name,
        region=destination.region,
        kind=destination.kind,
        tagline=destination.tagline,
        tags=list(destination.tags),
        place_count=len(destination.places),
        stay_count=match.stay_count,
        matched_places=[_place(place, destination) for place in matched],
    )


def _name(slug: str) -> str:
    destination = _catalog.get(slug)
    return destination.name if destination else slug


def _dish(dish: Dish) -> DishResponse:
    return DishResponse(
        slug=dish.slug,
        name=dish.name,
        local_name=dish.local_name,
        category=dish.category,
        category_label=_food.category_labels()[dish.category],
        diet=dish.diet,
        description=dish.description,
        where_note=dish.where_note,
        occasion=dish.occasion,
        photo=dish.photo,
        destinations=[
            DishDestinationResponse(slug=slug, name=_name(slug)) for slug in dish.destinations
        ],
    )


def _route(route: TrekRoute) -> TrekRouteResponse:
    return TrekRouteResponse(
        slug=route.slug,
        name=route.name,
        summary=route.summary,
        destinations=[DishDestinationResponse(slug=slug, name=_name(slug)) for slug in route.destinations],
        stages=[
            RouteStageResponse(
                name=stage.name, note=stage.note, altitude_m=stage.altitude_m, approximate=stage.approximate,
                place_slug=stage.place_slug, destination=stage.destination, side_trip=stage.side_trip, sleep=stage.sleep,
            )
            for stage in route.stages
        ],
        notes=[
            RouteNoteResponse(
                title=note.title,
                text=note.text,
                sources=[RouteNoteSourceResponse(label=item.label, url=item.url, date=item.date) for item in note.sources],
            )
            for note in route.notes
        ],
    )


@router.get('/destinations', response_model=list[DestinationSummaryResponse])
def list_destinations(
    q: str | None = Query(default=None, max_length=100),
    service: ExploreService = Depends(get_explore_service),
) -> list[DestinationSummaryResponse]:
    return [_summary(match) for match in service.search(q)]


@router.get('/destinations/{slug}', response_model=DestinationDetailResponse)
def get_destination(slug: str, service: ExploreService = Depends(get_explore_service)) -> DestinationDetailResponse:
    try:
        detail = service.destination(slug)
    except ApplicationError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from error
    destination, destination_map = detail.destination, detail.map
    return DestinationDetailResponse(
        slug=destination.slug,
        name=destination.name,
        region=destination.region,
        kind=destination.kind,
        tagline=destination.tagline,
        summary=destination.summary,
        best_time=destination.best_time,
        getting_there=destination.getting_there,
        tags=list(destination.tags),
        suggested_services=list(destination.suggested_services),
        places=[_place(place, destination) for place in destination.places],
        location=_location(destination_map.location) if destination_map else None,
        map_zoom=destination_map.zoom if destination_map else None,
        maps_query=_catalog.maps_query(destination),
        highlights=[
            HighlightResponse(
                title=item.title, kind=item.kind, when=item.when, description=item.description, place_slug=item.place_slug
            )
            for item in detail.highlights
        ],
        dishes=[_dish(dish) for dish in detail.dishes],
        routes=[_route(route) for route in detail.routes],
        stay_count=detail.stay_count,
    )


@router.get('/food', response_model=FoodGuideResponse)
def food_guide(
    category: str | None = Query(default=None, max_length=20),
    destination: str | None = Query(default=None, max_length=60),
    service: ExploreService = Depends(get_explore_service),
) -> FoodGuideResponse:
    guide = service.food_guide(category=category, destination=destination)
    return FoodGuideResponse(
        categories=[FoodCategoryResponse(key=key, label=label, count=count) for key, label, count in guide.category_counts],
        dishes=[_dish(dish) for dish in guide.dishes],
    )


@router.get('/languages', response_model=list[str])
def list_languages(service: ExploreService = Depends(get_explore_service)) -> list[str]:
    return list(service.languages())
