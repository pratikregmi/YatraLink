"""SQLAlchemy adapter for trip plan storage."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.domain.models import TripPlan


class TripPlanRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, plan_id: int) -> TripPlan | None:
        query = select(TripPlan).options(selectinload(TripPlan.items)).where(TripPlan.id == plan_id)
        return self.db.scalars(query).first()

    def list_for_user(self, user_id: int) -> list[TripPlan]:
        query = (
            select(TripPlan)
            .options(selectinload(TripPlan.items))
            .where(TripPlan.user_id == user_id)
            .order_by(TripPlan.updated_at.desc(), TripPlan.id.desc())
        )
        return list(self.db.scalars(query))

    def get_by_share_token(self, token: str) -> TripPlan | None:
        query = (
            select(TripPlan)
            .options(selectinload(TripPlan.items), joinedload(TripPlan.owner))
            .where(TripPlan.share_token == token)
        )
        return self.db.scalars(query).first()

    def count_for_user(self, user_id: int) -> int:
        return self.db.scalar(select(func.count()).select_from(TripPlan).where(TripPlan.user_id == user_id)) or 0
