"""Composition for the blogs feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.mail.wiring import build_notifier
from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.core.ports import Notifier
from app.features.blogs.media_storage import LocalMediaFiles
from app.features.blogs.repository import BlogRepository
from app.features.blogs.service import BlogService


def build_blog_service(db: Session, *, notifier: Notifier | None = None) -> BlogService:
    return BlogService(
        uow=SqlAlchemyUnitOfWork(db),
        store=BlogRepository(db),
        files=LocalMediaFiles(),
        notifier=notifier or build_notifier(),
    )


def get_blog_service(db: Session = Depends(get_db)) -> BlogService:
    return build_blog_service(db)
