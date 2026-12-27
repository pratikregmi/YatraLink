"""Ports of the blogs feature: post storage, media file storage and the shapes of writer input."""

from dataclasses import dataclass
from typing import BinaryIO, Protocol

from app.domain.models import BloggerProfile, BloggerStatus, BlogMedia, BlogMediaKind, BlogPost, BlogPostKind


@dataclass(frozen=True)
class StoredFile:
    storage_name: str
    kind: BlogMediaKind
    content_type: str
    size_bytes: int


class MediaFiles(Protocol):
    """Where uploaded photo and video files live."""

    def save_upload(self, stream: BinaryIO) -> StoredFile: ...

    def delete_file(self, storage_name: str) -> None: ...


class BlogStore(Protocol):
    def profile_for_user(self, user_id: int) -> BloggerProfile | None: ...

    def list_profiles(self, status: BloggerStatus | None = None) -> list[BloggerProfile]: ...

    def profile_counts(self) -> dict[str, int]: ...

    def post_counts_by_author(self, user_ids: list[int]) -> dict[int, dict[str, int]]: ...

    def list_public(
        self,
        *,
        destination_slug: str | None = None,
        kind: BlogPostKind | None = None,
        author_user_id: int | None = None,
        search: str | None = None,
        limit: int = 24,
        offset: int = 0,
    ) -> tuple[list[BlogPost], int]: ...

    def get_public_by_slug(self, slug: str) -> BlogPost | None: ...

    def get_post(self, post_id: int) -> BlogPost | None: ...

    def slug_exists(self, slug: str) -> bool: ...

    def list_for_author(self, user_id: int) -> list[BlogPost]: ...

    def list_for_admin(self, *, kind: BlogPostKind | None = None, hidden: bool | None = None) -> list[BlogPost]: ...

    def post_summary_counts(self) -> dict[str, int]: ...

    def count_waiting(self, user_id: int) -> int: ...

    def list_waiting(self) -> list[BlogPost]: ...

    def get_media(self, media_id: int) -> BlogMedia | None: ...

    def media_for_owner(self, owner_user_id: int, media_ids: list[int]) -> list[BlogMedia]: ...

    def unattached_media(self, owner_user_id: int) -> list[BlogMedia]: ...


class ProfileChanges(Protocol):
    bio: str | None
    home_base: str | None


class PostDraft(Protocol):
    title: str
    excerpt: str | None
    body: str
    destination_slug: str | None
    place_slug: str | None
    media_ids: list[int]
    cover_media_id: int | None
    publish: bool
