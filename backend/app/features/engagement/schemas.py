from datetime import datetime

from pydantic import BaseModel, Field


class CommentCreateRequest(BaseModel):
    body: str = Field(min_length=1, max_length=1200)
    parent_id: int | None = Field(default=None, ge=1)


class CommentAuthor(BaseModel):
    name: str
    # Set by the backend only: 'Story author' or 'YatraOne team'.
    label: str | None = None


class CommentResponse(BaseModel):
    id: int
    body: str | None
    removed: bool
    author: CommentAuthor | None
    created_at: datetime
    can_remove: bool
    replies: list['CommentResponse'] = []


class EngagementResponse(BaseModel):
    like_count: int
    liked_by_me: bool
    comment_count: int
    comments: list[CommentResponse]


class AdminCommentResponse(BaseModel):
    id: int
    body: str | None
    removed: bool
    removed_at: datetime | None
    is_reply: bool
    author_name: str
    author_email: str
    author_role: str
    story_title: str
    story_slug: str
    created_at: datetime
