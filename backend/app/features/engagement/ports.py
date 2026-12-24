"""Ports of the engagement feature: public stories, likes and comments."""

from datetime import datetime
from typing import Protocol

from app.domain.models import BlogPost, StoryComment, StoryLike


class PublicStories(Protocol):
    """Only stories readers can see: published, not hidden, by an approved author."""

    def get_public_by_slug(self, slug: str) -> BlogPost | None: ...


class Likes(Protocol):
    def find(self, post_id: int, user_id: int) -> StoryLike | None: ...

    def count(self, post_id: int) -> int: ...


class Comments(Protocol):
    def get(self, comment_id: int) -> StoryComment | None: ...

    def list_for_post(self, post_id: int) -> list[StoryComment]: ...

    def count_by_user_since(self, user_id: int, since: datetime) -> int: ...

    def list_recent(self, *, removed: bool | None = None, limit: int = 200) -> list[StoryComment]: ...
