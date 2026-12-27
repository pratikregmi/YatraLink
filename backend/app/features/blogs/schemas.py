from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.domain.models import BloggerStatus, BlogMediaKind, BlogPostKind, BlogPostStatus


class BlogMediaResponse(BaseModel):
    id: int
    kind: BlogMediaKind
    url: str
    content_type: str
    size_bytes: int
    caption: str | None
    is_cover: bool
    attached: bool


class BlogAuthorResponse(BaseModel):
    id: int
    full_name: str
    home_base: str | None
    bio: str | None
    # Who is writing: 'storyteller', 'traveler' or 'local_guide'. Says nothing about verification.
    writer_type: str


class BlogPostSummaryResponse(BaseModel):
    id: int
    slug: str
    kind: BlogPostKind
    title: str
    excerpt: str
    destination_slug: str | None
    destination_name: str | None
    place_slug: str | None
    place_name: str | None
    author: BlogAuthorResponse | None
    photo_assets: list[str]
    cover_media: BlogMediaResponse | None
    has_video: bool
    photo_count: int
    reading_minutes: int
    is_sample: bool
    published_at: datetime | None


class BlogPostDetailResponse(BlogPostSummaryResponse):
    body: str
    media: list[BlogMediaResponse]


class MyBlogPostResponse(BlogPostDetailResponse):
    status: BlogPostStatus
    is_hidden: bool
    created_at: datetime
    updated_at: datetime
    needs_review: bool
    submitted_at: datetime | None
    reviewed_at: datetime | None
    review_note: str | None


class AdminBlogPostResponse(BlogPostSummaryResponse):
    status: BlogPostStatus
    is_hidden: bool
    author_email: str | None
    author_status: BloggerStatus | None


class ReviewBlogPostResponse(AdminBlogPostResponse):
    body: str
    media: list[BlogMediaResponse]
    submitted_at: datetime | None
    was_published_before: bool


class BlogListResponse(BaseModel):
    items: list[BlogPostSummaryResponse]
    total: int


class BloggerProfileResponse(BaseModel):
    user_id: int
    full_name: str
    status: BloggerStatus
    bio: str | None
    home_base: str | None
    created_at: datetime
    reviewed_at: datetime | None
    published_count: int


class AdminBloggerResponse(BloggerProfileResponse):
    email: str
    email_verified: bool
    is_active: bool
    is_sample: bool
    draft_count: int


class PublicBloggerResponse(BaseModel):
    id: int
    full_name: str
    writer_type: str
    bio: str | None
    home_base: str | None
    joined_at: datetime
    posts: list[BlogPostSummaryResponse]


def _clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class BloggerProfileUpdateRequest(BaseModel):
    bio: str | None = Field(default=None, max_length=1000)
    home_base: str | None = Field(default=None, max_length=120)

    _clean = field_validator('bio', 'home_base')(_clean_text)


class BlogPostWriteRequest(BaseModel):
    title: str = Field(min_length=5, max_length=160)
    excerpt: str | None = Field(default=None, max_length=320)
    body: str = Field(min_length=40, max_length=20000)
    destination_slug: str | None = Field(default=None, max_length=80)
    place_slug: str | None = Field(default=None, max_length=80)
    media_ids: list[int] = Field(default_factory=list, max_length=20)
    cover_media_id: int | None = None
    publish: bool = False

    @field_validator('title', 'body')
    @classmethod
    def _strip_required(cls, value: str) -> str:
        return value.strip()

    _clean_optional = field_validator('excerpt', 'destination_slug', 'place_slug')(_clean_text)


class BloggerReviewRequest(BaseModel):
    status: BloggerStatus


class PostVisibilityRequest(BaseModel):
    hidden: bool


class StoryReviewRequest(BaseModel):
    decision: Literal['approve', 'reject']
    note: str | None = Field(default=None, max_length=500)


class BlogAdminSummaryResponse(BaseModel):
    bloggers_by_status: dict[str, int]
    published_posts: int
    hidden_posts: int
    guide_posts: int
    waiting_posts: int
