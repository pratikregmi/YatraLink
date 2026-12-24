"""HTTP adapter for permits, entry fees and seasons (mounted at /travel-info)."""

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.errors import ApplicationError
from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.travel_info.catalog import KIND_LABELS, NTB_CLIMATE, DHM_MONSOON, GuideRule, Permit, Source
from app.features.travel_info.schemas import (
    ClimateResponse,
    DestinationSeasonResponse,
    DestinationTravelInfoResponse,
    FeeResponse,
    GuideRuleResponse,
    MonthResponse,
    PermitResponse,
    PlaceRef,
    SeasonResponse,
    SourceResponse,
    TravelOverviewResponse,
)
from app.features.travel_info.service import TravelInfoService
from app.features.travel_info.wiring import get_travel_info_service

router = APIRouter()
_destinations = StaticDestinationCatalog()


def _fail(error: ApplicationError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.detail)


def _sources(sources: tuple[Source, ...]) -> list[SourceResponse]:
    return [SourceResponse(label=label, url=url) for label, url in sources]


def _place(slug: str) -> PlaceRef:
    return PlaceRef(slug=slug, name=_destinations.get(slug).name)


def _permit(permit: Permit) -> PermitResponse:
    return PermitResponse(
        slug=permit.slug,
        name=permit.name,
        kind=permit.kind,
        kind_label=KIND_LABELS[permit.kind],
        summary=permit.summary,
        where=permit.where,
        fees=[FeeResponse(who=fee.who, amount=fee.amount) for fee in permit.fees],
        fee_note=permit.fee_note,
        rules=list(permit.rules),
        destinations=[_place(slug) for slug in permit.destinations],
        sources=_sources(permit.sources),
    )


def _guide_rule(rule: GuideRule, exception: str = '') -> GuideRuleResponse:
    return GuideRuleResponse(text=rule.text, exception=exception, sources=_sources(rule.sources))


@router.get('', response_model=TravelOverviewResponse)
def overview(service: TravelInfoService = Depends(get_travel_info_service)) -> TravelOverviewResponse:
    result = service.overview()
    return TravelOverviewResponse(
        checked=result.checked,
        notice=result.notice,
        permits=[_permit(permit) for permit in result.permits],
        guide_rule=_guide_rule(result.guide_rule, result.guide_rule.note),
        seasons=[SeasonResponse(name=s.name, months=list(s.months), description=s.description) for s in result.seasons],
        season_intro=result.season_intro,
        season_sources=_sources((NTB_CLIMATE, DHM_MONSOON)),
    )


@router.get('/permits', response_model=list[PermitResponse])
def permits(
    destination: list[str] = Query(default=[], max_length=20),
    service: TravelInfoService = Depends(get_travel_info_service),
) -> list[PermitResponse]:
    try:
        return [_permit(permit) for permit in service.permits_for(destination)]
    except ApplicationError as error:
        raise _fail(error) from error


@router.get('/destinations/{slug}', response_model=DestinationTravelInfoResponse)
def destination(slug: str, service: TravelInfoService = Depends(get_travel_info_service)) -> DestinationTravelInfoResponse:
    try:
        result = service.destination(slug)
    except ApplicationError as error:
        raise _fail(error) from error
    season = result.season
    return DestinationTravelInfoResponse(
        destination=_place(slug),
        checked=result.checked,
        notice=result.notice,
        permits=[_permit(permit) for permit in result.permits],
        guide_rule=_guide_rule(result.guide_rule, result.guide_exception) if result.guide_rule else None,
        season=DestinationSeasonResponse(
            best_time=_destinations.get(slug).best_time,
            months=[MonthResponse(**asdict(month)) for month in season.months],
            note=season.note,
            climate=ClimateResponse(**asdict(season.climate)) if season.climate else None,
            sources=_sources(season.sources),
        ),
    )
