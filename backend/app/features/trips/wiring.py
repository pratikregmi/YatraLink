"""Composition for the trip planner."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.features.trips.repository import TripPlanRepository
from app.features.trips.service import TripPlanService
from app.features.trips.target_repository import CatalogPlanTargets


def build_trip_plan_service(db: Session) -> TripPlanService:
    return TripPlanService(uow=SqlAlchemyUnitOfWork(db), plans=TripPlanRepository(db), targets=CatalogPlanTargets(db))


def get_trip_plan_service(db: Session = Depends(get_db)) -> TripPlanService:
    return build_trip_plan_service(db)
