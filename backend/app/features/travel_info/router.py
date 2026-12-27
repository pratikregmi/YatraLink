"""HTTP adapter for permits, entry fees, seasons and safety (mounted at /travel-info)."""

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.errors import ApplicationError
from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.travel_info.catalog import KIND_LABELS, NTB_CLIMATE, DHM_MONSOON, GuideRule, Permit, Source
from app.features.travel_info import safety as safety_facts
from app.features.travel_info.safety import LocalSafety, Phone
from app.features.travel_info.schemas import (
    AidPostResponse,
    LocalSafetyResponse,
    PhoneResponse,
    PostResponse,
    SafetyOverviewResponse,
    SafetySectionResponse,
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


# ---------- safety ----------


def _phone(phone: Phone) -> PhoneResponse:
    return PhoneResponse(label=phone.label, number=phone.number, tel=phone.tel, note=phone.note)


def _local(local: LocalSafety) -> LocalSafetyResponse:
    return LocalSafetyResponse(
        destination=_place(local.slug),
        tourist_police=[
            PostResponse(place=post.place, phone=_phone(post.phone) if post.phone else None, temporary=post.temporary) for post in local.posts
        ],
        high_altitude=local.high_altitude,
        high_altitude_note=safety_facts.HIGH_ALTITUDE_NOTE if local.high_altitude else '',
        aid_post=AidPostResponse(name=local.aid_post.name, altitude_m=local.aid_post.altitude_m, note=local.aid_post.note) if local.aid_post else None,
        note=local.note,
        sources=_sources(safety_facts.LOCAL_SOURCES),
    )


@router.get('/safety', response_model=SafetyOverviewResponse)
def safety(service: TravelInfoService = Depends(get_travel_info_service)) -> SafetyOverviewResponse:
    result = service.safety()
    return SafetyOverviewResponse(
        checked=result.checked,
        notice=result.notice,
        emergency_numbers=[_phone(phone) for phone in result.emergency_numbers],
        emergency_sources=_sources(safety_facts.EMERGENCY_SOURCES),
        tourist_police_office=_phone(safety_facts.TOURIST_POLICE_OFFICE),
        rescue_office=_phone(safety_facts.HRA_OFFICE),
        sections=[
            SafetySectionResponse(
                slug=section.slug,
                title=section.title,
                points=list(section.points),
                warning_title=section.warning_title,
                warnings=list(section.warnings),
                sources=_sources(section.sources),
            )
            for section in result.sections
        ],
    )


@router.get('/safety/places', response_model=list[LocalSafetyResponse])
def local_safety(
    destination: list[str] = Query(default=[], max_length=20),
    service: TravelInfoService = Depends(get_travel_info_service),
) -> list[LocalSafetyResponse]:
    try:
        return [_local(local) for local in service.local_safety(destination)]
    except ApplicationError as error:
        raise _fail(error) from error
