"""SQLAlchemy adapters for the engagement ports."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.domain.models import StoryComment, StoryLike


class LikeRepository:
    def __init__(self, db: Session):
        self.db = db

    def find(self, post_id: int, user_id: int) -> StoryLike | None:
        return self.db.scalars(select(StoryLike).where(StoryLike.post_id == post_id, StoryLike.user_id == user_id)).first()

    def count(self, post_id: int) -> int:
        return self.db.scalar(select(func.count()).select_from(StoryLike).where(StoryLike.post_id == post_id)) or 0


class CommentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, comment_id: int) -> StoryComment | None:
        query = select(StoryComment).options(joinedload(StoryComment.post)).where(StoryComment.id == comment_id)
        return self.db.scalars(query).first()

    def list_for_post(self, post_id: int) -> list[StoryComment]:
        query = (
            select(StoryComment)
            .options(joinedload(StoryComment.author))
            .where(StoryComment.post_id == post_id)
            .order_by(StoryComment.created_at, StoryComment.id)
        )
        return list(self.db.scalars(query))

    def list_recent(self, *, removed: bool | None = None, limit: int = 200) -> list[StoryComment]:
        query = select(StoryComment).options(joinedload(StoryComment.author), joinedload(StoryComment.post))
        if removed is True:
            query = query.where(StoryComment.removed_at.is_not(None))
        elif removed is False:
            query = query.where(StoryComment.removed_at.is_(None))
        return list(self.db.scalars(query.order_by(StoryComment.id.desc()).limit(limit)))

    def count_by_user_since(self, user_id: int, since: datetime) -> int:
        query = select(func.count()).select_from(StoryComment).where(
            StoryComment.user_id == user_id,
            StoryComment.created_at >= since,
        )
        return self.db.scalar(query) or 0
