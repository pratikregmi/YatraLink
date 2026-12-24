"""Composition for the engagement feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.features.admin.repository import AuditLogRepository
from app.features.blogs.repository import BlogRepository
from app.features.engagement.repository import CommentRepository, LikeRepository
from app.features.engagement.service import EngagementService


def build_engagement_service(db: Session, *, now=None) -> EngagementService:
    extra = {'now': now} if now is not None else {}
    return EngagementService(
        uow=SqlAlchemyUnitOfWork(db),
        stories=BlogRepository(db),
        likes=LikeRepository(db),
        comments=CommentRepository(db),
        audit=AuditLogRepository(db),
        **extra,
    )


def get_engagement_service(db: Session = Depends(get_db)) -> EngagementService:
    return build_engagement_service(db)
