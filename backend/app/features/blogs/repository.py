"""Database access for blogger profiles, blog posts and blog media."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.domain.models import (
    BloggerProfile,
    BloggerStatus,
    BlogMedia,
    BlogPost,
    BlogPostKind,
    BlogPostStatus,
    User,
    UserRole,
)

# Travelers and local guides whose stories reach PUBLISHED only through admin review.
REVIEWED_ROLES = (UserRole.TOURIST, UserRole.LOCAL_GUIDE, UserRole.PROVIDER)


class BlogRepository:
    def __init__(self, db: Session):
        self.db = db

    # ---------- bloggers ----------

    def profile_for_user(self, user_id: int) -> BloggerProfile | None:
        return self.db.scalar(
            select(BloggerProfile).options(joinedload(BloggerProfile.user)).where(BloggerProfile.user_id == user_id),
        )

    def list_profiles(self, status: BloggerStatus | None = None) -> list[BloggerProfile]:
        query = select(BloggerProfile).options(joinedload(BloggerProfile.user)).order_by(BloggerProfile.created_at.desc())
        if status is not None:
            query = query.where(BloggerProfile.status == status)
        return list(self.db.scalars(query))

    def profile_counts(self) -> dict[str, int]:
        rows = self.db.execute(select(BloggerProfile.status, func.count()).group_by(BloggerProfile.status))
        return {status.value: count for status, count in rows}

    def post_counts_by_author(self, user_ids: list[int]) -> dict[int, dict[str, int]]:
        if not user_ids:
            return {}
        rows = self.db.execute(
            select(BlogPost.author_user_id, BlogPost.status, func.count())
            .where(BlogPost.author_user_id.in_(user_ids))
            .group_by(BlogPost.author_user_id, BlogPost.status),
        )
        counts: dict[int, dict[str, int]] = {}
        for author_id, status, count in rows:
            counts.setdefault(author_id, {})[status.value] = count
        return counts

    # ---------- posts ----------

    def _with_relations(self, query):
        return query.options(
            selectinload(BlogPost.media),
            joinedload(BlogPost.author).joinedload(User.blogger_profile),
        )

    def _public_filter(self, query):
        """Published, not hidden, and a YatraOne guide, a story by an approved, active storyteller,
        or a reviewed story by an active traveler or local guide."""
        approved_authors = (
            select(BloggerProfile.user_id)
            .join(User, User.id == BloggerProfile.user_id)
            .where(BloggerProfile.status == BloggerStatus.APPROVED, User.is_active.is_(True))
        )
        reviewed_authors = select(User.id).where(User.role.in_(REVIEWED_ROLES), User.is_active.is_(True))
        return query.where(
            BlogPost.status == BlogPostStatus.PUBLISHED,
            BlogPost.is_hidden.is_(False),
            or_(
                BlogPost.kind == BlogPostKind.GUIDE,
                BlogPost.author_user_id.in_(approved_authors),
                BlogPost.author_user_id.in_(reviewed_authors),
            ),
        )

    def list_public(
        self,
        *,
        destination_slug: str | None = None,
        kind: BlogPostKind | None = None,
        author_user_id: int | None = None,
        search: str | None = None,
        limit: int = 24,
        offset: int = 0,
    ) -> tuple[list[BlogPost], int]:
        query = self._public_filter(select(BlogPost))
        if destination_slug:
            query = query.where(BlogPost.destination_slug == destination_slug)
        if kind is not None:
            query = query.where(BlogPost.kind == kind)
        if author_user_id is not None:
            query = query.where(BlogPost.author_user_id == author_user_id)
        if search:
            pattern = f'%{search.lower()}%'
            query = query.where(
                or_(func.lower(BlogPost.title).like(pattern), func.lower(BlogPost.excerpt).like(pattern)),
            )
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        items = self.db.scalars(
            self._with_relations(query)
            .order_by(BlogPost.published_at.desc(), BlogPost.id.desc())
            .limit(limit)
            .offset(offset),
        ).unique()
        return list(items), total

    def get_public_by_slug(self, slug: str) -> BlogPost | None:
        query = self._public_filter(select(BlogPost)).where(BlogPost.slug == slug)
        return self.db.scalars(self._with_relations(query)).unique().first()

    def get_post(self, post_id: int) -> BlogPost | None:
        return self.db.scalars(self._with_relations(select(BlogPost).where(BlogPost.id == post_id))).unique().first()

    def get_post_by_slug(self, slug: str) -> BlogPost | None:
        return self.db.scalar(select(BlogPost).where(BlogPost.slug == slug))

    def slug_exists(self, slug: str) -> bool:
        return self.db.scalar(select(func.count()).where(BlogPost.slug == slug)) > 0

    def list_for_author(self, user_id: int) -> list[BlogPost]:
        query = select(BlogPost).where(BlogPost.author_user_id == user_id).order_by(BlogPost.updated_at.desc())
        return list(self.db.scalars(self._with_relations(query)).unique())

    def list_for_admin(self, *, kind: BlogPostKind | None = None, hidden: bool | None = None) -> list[BlogPost]:
        query = select(BlogPost).where(BlogPost.status == BlogPostStatus.PUBLISHED)
        if kind is not None:
            query = query.where(BlogPost.kind == kind)
        if hidden is not None:
            query = query.where(BlogPost.is_hidden.is_(hidden))
        query = query.order_by(BlogPost.published_at.desc(), BlogPost.id.desc())
        return list(self.db.scalars(self._with_relations(query)).unique())

    def count_waiting(self, user_id: int) -> int:
        return self.db.scalar(
            select(func.count()).where(BlogPost.author_user_id == user_id, BlogPost.status == BlogPostStatus.PENDING),
        ) or 0

    def list_waiting(self) -> list[BlogPost]:
        query = select(BlogPost).where(BlogPost.status == BlogPostStatus.PENDING).order_by(BlogPost.submitted_at, BlogPost.id)
        return list(self.db.scalars(self._with_relations(query)).unique())

    def post_summary_counts(self) -> dict[str, int]:
        published = BlogPost.status == BlogPostStatus.PUBLISHED
        return {
            'published_posts': self.db.scalar(select(func.count()).where(published, BlogPost.is_hidden.is_(False))) or 0,
            'hidden_posts': self.db.scalar(select(func.count()).where(published, BlogPost.is_hidden.is_(True))) or 0,
            'guide_posts': self.db.scalar(select(func.count()).where(published, BlogPost.kind == BlogPostKind.GUIDE)) or 0,
            'waiting_posts': self.db.scalar(select(func.count()).where(BlogPost.status == BlogPostStatus.PENDING)) or 0,
        }

    # ---------- media ----------

    def get_media(self, media_id: int) -> BlogMedia | None:
        return self.db.get(BlogMedia, media_id)

    def media_for_owner(self, owner_user_id: int, media_ids: list[int]) -> list[BlogMedia]:
        if not media_ids:
            return []
        return list(
            self.db.scalars(
                select(BlogMedia).where(BlogMedia.owner_user_id == owner_user_id, BlogMedia.id.in_(media_ids)),
            ),
        )

    def unattached_media(self, owner_user_id: int) -> list[BlogMedia]:
        return list(
            self.db.scalars(
                select(BlogMedia)
                .where(BlogMedia.owner_user_id == owner_user_id, BlogMedia.post_id.is_(None))
                .order_by(BlogMedia.id),
            ),
        )
