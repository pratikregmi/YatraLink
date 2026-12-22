"""Business rules for traveler stories, YatraLink guides and blogger approval."""

import re
import secrets
import unicodedata
from datetime import datetime, timezone
from typing import BinaryIO

from sqlalchemy.orm import Session

from app.application.exceptions import ApplicationError
from app.application.services.notification_service import NotificationService
from app.features.blogs import media_storage
from app.features.blogs.repository import BlogRepository
from app.features.blogs.schemas import BloggerProfileUpdateRequest, BlogPostWriteRequest
from app.features.explore.catalog import DESTINATIONS_BY_SLUG
from app.models import (
    BloggerProfile,
    BloggerStatus,
    BlogMedia,
    BlogMediaKind,
    BlogPost,
    BlogPostKind,
    BlogPostStatus,
    User,
    UserRole,
)

MAX_MEDIA_PER_POST = 20
MAX_UNATTACHED_MEDIA = 30


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    slug = re.sub(r'[^a-z0-9]+', '-', ascii_text.lower()).strip('-')
    return slug[:60].strip('-') or 'story'


def make_excerpt(body: str, limit: int = 220) -> str:
    pieces = []
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        line = line.lstrip('-').strip()
        # List items and short lines often have no closing punctuation; add a
        # full stop so they don't run together in the summary.
        if line and line[-1] not in '.!?…:;,"\')':
            line += '.'
        pieces.append(line)
    text = ' '.join(pieces)
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(' ', 1)[0].rstrip(',.;:') + '…'


class BlogService:
    def __init__(self, db: Session, notifications: NotificationService | None = None):
        self.db = db
        self.repo = BlogRepository(db)
        self._notifications = notifications

    @property
    def notifications(self) -> NotificationService:
        if self._notifications is None:
            self._notifications = NotificationService()
        return self._notifications

    # ---------- blogger access ----------

    def profile_for(self, user: User) -> BloggerProfile:
        if user.role != UserRole.BLOGGER:
            raise ApplicationError('Only storyteller accounts can do this.', 403)
        profile = self.repo.profile_for_user(user.id)
        if profile is None:
            # Accounts made before blogger profiles existed get one on first use.
            profile = BloggerProfile(user_id=user.id, status=BloggerStatus.PENDING)
            self.db.add(profile)
            self.db.commit()
            profile = self.repo.profile_for_user(user.id)
        return profile

    def approved_profile_for(self, user: User) -> BloggerProfile:
        profile = self.profile_for(user)
        if profile.status != BloggerStatus.APPROVED:
            messages = {
                BloggerStatus.PENDING: 'Your storyteller account is waiting for admin approval. You can write once it is approved.',
                BloggerStatus.REJECTED: 'Your storyteller account was not approved for publishing.',
                BloggerStatus.SUSPENDED: 'Publishing is paused for your account. Contact YatraLink support.',
            }
            raise ApplicationError(messages.get(profile.status, 'Your account cannot publish yet.'), 403)
        return profile

    def update_profile(self, user: User, payload: BloggerProfileUpdateRequest) -> BloggerProfile:
        profile = self.profile_for(user)
        profile.bio = payload.bio
        profile.home_base = payload.home_base
        self.db.commit()
        return self.repo.profile_for_user(user.id)

    # ---------- media ----------

    def upload_media(self, user: User, stream: BinaryIO, caption: str | None) -> BlogMedia:
        self.approved_profile_for(user)
        if len(self.repo.unattached_media(user.id)) >= MAX_UNATTACHED_MEDIA:
            raise ApplicationError('Attach or remove some of your uploads before adding more.', 429)
        stored = media_storage.save_upload(stream)
        media = BlogMedia(
            owner_user_id=user.id,
            kind=stored.kind,
            storage_name=stored.storage_name,
            content_type=stored.content_type,
            size_bytes=stored.size_bytes,
            caption=(caption or '').strip()[:200] or None,
        )
        self.db.add(media)
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            media_storage.delete_file(stored.storage_name)
            raise
        self.db.refresh(media)
        return media

    def delete_media(self, user: User, media_id: int) -> None:
        media = self.repo.get_media(media_id)
        if media is None or media.owner_user_id != user.id:
            raise ApplicationError('Upload not found', 404)
        storage_name = media.storage_name
        self.db.delete(media)
        self.db.commit()
        media_storage.delete_file(storage_name)

    # ---------- posts ----------

    def _validate_location(self, destination_slug: str | None, place_slug: str | None) -> None:
        if destination_slug is None:
            if place_slug is not None:
                raise ApplicationError('Choose the destination for this place.', 422)
            return
        destination = DESTINATIONS_BY_SLUG.get(destination_slug)
        if destination is None:
            raise ApplicationError('Unknown destination', 422)
        if place_slug is not None and place_slug not in {place.slug for place in destination.places}:
            raise ApplicationError(f'That place is not in {destination.name}.', 422)

    def _unique_slug(self, title: str) -> str:
        base = slugify(title)
        while True:
            candidate = f'{base}-{secrets.token_hex(3)}'
            if not self.repo.slug_exists(candidate):
                return candidate

    def _attach_media(self, user: User, post: BlogPost, media_ids: list[int], cover_media_id: int | None) -> list[str]:
        """Attaches media in the given order. Returns storage names of media removed from the post."""
        ordered_ids = list(dict.fromkeys(media_ids))
        if len(ordered_ids) > MAX_MEDIA_PER_POST:
            raise ApplicationError(f'A story can have at most {MAX_MEDIA_PER_POST} photos and videos.', 422)
        found = {media.id: media for media in self.repo.media_for_owner(user.id, ordered_ids)}
        for media_id in ordered_ids:
            media = found.get(media_id)
            if media is None or (media.post_id is not None and media.post_id != post.id):
                raise ApplicationError('One of the photos or videos could not be found.', 422)
        if cover_media_id is not None:
            cover = found.get(cover_media_id)
            if cover is None or cover.kind != BlogMediaKind.IMAGE:
                raise ApplicationError('The cover must be one of this story’s photos.', 422)

        removed = [media for media in list(post.media) if media.id not in found]
        removed_names = [media.storage_name for media in removed]
        for media in removed:
            self.db.delete(media)

        first_image = next((found[i].id for i in ordered_ids if found[i].kind == BlogMediaKind.IMAGE), None)
        cover_id = cover_media_id or first_image
        for position, media_id in enumerate(ordered_ids):
            media = found[media_id]
            media.post_id = post.id
            media.position = position
            media.is_cover = media.id == cover_id
        return removed_names

    def create_post(self, user: User, payload: BlogPostWriteRequest) -> BlogPost:
        self.approved_profile_for(user)
        self._validate_location(payload.destination_slug, payload.place_slug)
        now = datetime.now(timezone.utc)
        post = BlogPost(
            slug=self._unique_slug(payload.title),
            kind=BlogPostKind.STORY,
            title=payload.title,
            excerpt=payload.excerpt or make_excerpt(payload.body),
            body=payload.body,
            destination_slug=payload.destination_slug,
            place_slug=payload.place_slug,
            author_user_id=user.id,
            status=BlogPostStatus.PUBLISHED if payload.publish else BlogPostStatus.DRAFT,
            is_hidden=False,
            is_sample=False,
            photo_assets='',
            published_at=now if payload.publish else None,
        )
        self.db.add(post)
        self.db.flush()
        self._attach_media(user, post, payload.media_ids, payload.cover_media_id)
        self.db.commit()
        return self.repo.get_post(post.id)

    def _own_post(self, user: User, post_id: int) -> BlogPost:
        post = self.repo.get_post(post_id)
        if post is None or post.author_user_id != user.id:
            raise ApplicationError('Story not found', 404)
        return post

    def update_post(self, user: User, post_id: int, payload: BlogPostWriteRequest) -> BlogPost:
        self.approved_profile_for(user)
        post = self._own_post(user, post_id)
        self._validate_location(payload.destination_slug, payload.place_slug)
        post.title = payload.title
        post.body = payload.body
        post.excerpt = payload.excerpt or make_excerpt(payload.body)
        post.destination_slug = payload.destination_slug
        post.place_slug = payload.place_slug
        if payload.publish and post.status != BlogPostStatus.PUBLISHED:
            post.status = BlogPostStatus.PUBLISHED
            post.published_at = post.published_at or datetime.now(timezone.utc)
        elif not payload.publish:
            post.status = BlogPostStatus.DRAFT
        removed = self._attach_media(user, post, payload.media_ids, payload.cover_media_id)
        self.db.commit()
        for storage_name in removed:
            media_storage.delete_file(storage_name)
        self.db.expire_all()
        return self.repo.get_post(post.id)

    def delete_post(self, user: User, post_id: int) -> None:
        post = self._own_post(user, post_id)
        storage_names = [media.storage_name for media in post.media]
        for media in list(post.media):
            self.db.delete(media)
        self.db.delete(post)
        self.db.commit()
        for storage_name in storage_names:
            media_storage.delete_file(storage_name)

    def my_posts(self, user: User) -> list[BlogPost]:
        self.profile_for(user)
        return self.repo.list_for_author(user.id)

    def my_post(self, user: User, post_id: int) -> BlogPost:
        self.profile_for(user)
        return self._own_post(user, post_id)

    # ---------- public ----------

    def public_post(self, slug: str) -> BlogPost:
        post = self.repo.get_public_by_slug(slug)
        if post is None:
            raise ApplicationError('Story not found', 404)
        return post

    def public_author(self, user_id: int) -> tuple[BloggerProfile, list[BlogPost]]:
        profile = self.repo.profile_for_user(user_id)
        if profile is None or profile.status != BloggerStatus.APPROVED or not profile.user.is_active:
            raise ApplicationError('Storyteller not found', 404)
        posts, _ = self.repo.list_public(author_user_id=user_id, limit=100)
        return profile, posts

    # ---------- admin ----------

    def review_blogger(self, admin: User, user_id: int, status: BloggerStatus) -> BloggerProfile:
        profile = self.repo.profile_for_user(user_id)
        if profile is None:
            raise ApplicationError('Storyteller not found', 404)
        if profile.status == status:
            return profile
        profile.status = status
        profile.reviewed_at = datetime.now(timezone.utc)
        profile.reviewed_by_user_id = admin.id
        self.db.commit()
        profile = self.repo.profile_for_user(user_id)
        self.notifications.blogger_reviewed(profile)
        return profile

    def set_post_hidden(self, post_id: int, hidden: bool) -> BlogPost:
        post = self.repo.get_post(post_id)
        if post is None or post.status != BlogPostStatus.PUBLISHED:
            raise ApplicationError('Story not found', 404)
        post.is_hidden = hidden
        self.db.commit()
        return self.repo.get_post(post_id)
