"""Read-only destination catalog for travelers."""

from fastapi import APIRouter, HTTPException, Query, status

from app.features.explore.catalog import (
    DESTINATIONS_BY_SLUG,
    SUPPORTED_LANGUAGES,
    Destination,
    Place,
    search_destinations,
)
from app.features.explore.food import CATEGORY_LABELS, DISHES, Dish, dishes_for
from app.features.explore.highlights import HIGHLIGHTS
from app.features.explore.locations import (
    DESTINATION_MAPS,
    PLACE_LOCATIONS,
    Location,
    destination_maps_query,
    place_maps_query,
)
from app.features.explore.routes import TrekRoute, routes_for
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
from app.features.stays.catalog import STAYS


router = APIRouter()

STAY_COUNTS: dict[str, int] = {}
for _stay in STAYS:
    STAY_COUNTS[_stay.destination] = STAY_COUNTS.get(_stay.destination, 0) + 1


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
        location=_location(PLACE_LOCATIONS.get(place.slug)),
        maps_query=place_maps_query(destination.slug, place.slug, place.name),
    )


def _summary(destination: Destination, matched: list[Place]) -> DestinationSummaryResponse:
    return DestinationSummaryResponse(
        slug=destination.slug,
        name=destination.name,
        region=destination.region,
        kind=destination.kind,
        tagline=destination.tagline,
        tags=list(destination.tags),
        place_count=len(destination.places),
        stay_count=STAY_COUNTS.get(destination.slug, 0),
        matched_places=[_place(place, destination) for place in matched],
    )


def _dish(dish: Dish) -> DishResponse:
    return DishResponse(
        slug=dish.slug,
        name=dish.name,
        local_name=dish.local_name,
        category=dish.category,
        category_label=CATEGORY_LABELS[dish.category],
        diet=dish.diet,
        description=dish.description,
        where_note=dish.where_note,
        occasion=dish.occasion,
        photo=dish.photo,
        destinations=[
            DishDestinationResponse(slug=slug, name=DESTINATIONS_BY_SLUG[slug].name) for slug in dish.destinations
        ],
    )


def _route(route: TrekRoute) -> TrekRouteResponse:
    return TrekRouteResponse(
        slug=route.slug,
        name=route.name,
        summary=route.summary,
        destinations=[DishDestinationResponse(slug=slug, name=DESTINATIONS_BY_SLUG[slug].name) for slug in route.destinations],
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
def list_destinations(q: str | None = Query(default=None, max_length=100)) -> list[DestinationSummaryResponse]:
    return [_summary(destination, matched) for destination, matched in search_destinations(q)]


@router.get('/destinations/{slug}', response_model=DestinationDetailResponse)
def get_destination(slug: str) -> DestinationDetailResponse:
    destination = DESTINATIONS_BY_SLUG.get(slug.lower())
    if destination is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Destination not found')
    destination_map = DESTINATION_MAPS.get(destination.slug)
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
        maps_query=destination_maps_query(destination.slug, destination.name),
        highlights=[
            HighlightResponse(
                title=item.title, kind=item.kind, when=item.when, description=item.description, place_slug=item.place_slug
            )
            for item in HIGHLIGHTS.get(destination.slug, ())
        ],
        dishes=[_dish(dish) for dish in dishes_for(destination.slug)],
        routes=[_route(route) for route in routes_for(destination.slug)],
        stay_count=STAY_COUNTS.get(destination.slug, 0),
    )


@router.get('/food', response_model=FoodGuideResponse)
def food_guide(
    category: str | None = Query(default=None, max_length=20),
    destination: str | None = Query(default=None, max_length=60),
) -> FoodGuideResponse:
    dishes = [
        dish
        for dish in DISHES
        if (not category or dish.category == category) and (not destination or destination in dish.destinations)
    ]
    return FoodGuideResponse(
        categories=[
            FoodCategoryResponse(key=key, label=label, count=sum(1 for dish in DISHES if dish.category == key))
            for key, label in CATEGORY_LABELS.items()
        ],
        dishes=[_dish(dish) for dish in dishes],
    )


@router.get('/languages', response_model=list[str])
def list_languages() -> list[str]:
    return list(SUPPORTED_LANGUAGES)
