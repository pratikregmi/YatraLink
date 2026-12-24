"""Composition for the reviews feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.features.bookings.repository import BookingRepository
from app.features.reviews.repository import ReviewRepository
from app.features.reviews.service import ReviewService


def build_review_service(db: Session) -> ReviewService:
    return ReviewService(uow=SqlAlchemyUnitOfWork(db), bookings=BookingRepository(db), reviews=ReviewRepository(db))


def get_review_service(db: Session = Depends(get_db)) -> ReviewService:
    return build_review_service(db)
