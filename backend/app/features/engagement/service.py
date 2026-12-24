"""Likes and comments on published stories. Framework-free: storage comes in through ports."""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.core.clock import utc_now
from app.core.errors import ApplicationError
from app.core.ports import UnitOfWork
from app.domain.models import BlogPost, StoryComment, StoryLike, User, UserRole
from app.features.admin.ports import AuditLog
from app.features.engagement.ports import Comments, Likes, PublicStories

MAX_COMMENT_LENGTH = 1000
COMMENT_BURST = 8
COMMENT_WINDOW = timedelta(minutes=10)


@dataclass
class CommentThread:
    comment: StoryComment
    can_remove: bool
    replies: list['CommentThread'] = field(default_factory=list)


@dataclass
class StoryEngagement:
    post: BlogPost
    like_count: int
    liked_by_me: bool
    comment_count: int
    threads: list[CommentThread]


def clean_comment(text: str) -> str:
    lines = [line.rstrip() for line in text.replace('\r\n', '\n').strip().split('\n')]
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(lines))


class EngagementService:
    def __init__(
        self,
        *,
        uow: UnitOfWork,
        stories: PublicStories,
        likes: Likes,
        comments: Comments,
        audit: AuditLog,
        now: Callable[[], datetime] = utc_now,
    ):
        self.uow = uow
        self.stories = stories
        self.likes = likes
        self.comments = comments
        self.audit = audit
        self.now = now

    def _story(self, slug: str) -> BlogPost:
        post = self.stories.get_public_by_slug(slug)
        if post is None:
            raise ApplicationError('Story not found', 404)
        return post

    @staticmethod
    def _can_remove(viewer: User | None, post: BlogPost, comment: StoryComment) -> bool:
        if viewer is None or comment.is_removed:
            return False
        return viewer.id == comment.user_id or viewer.id == post.author_user_id or viewer.role == UserRole.ADMIN

    # ---------- reading ----------

    def engagement(self, slug: str, viewer: User | None = None) -> StoryEngagement:
        post = self._story(slug)
        threads: dict[int, CommentThread] = {}
        replies: list[StoryComment] = []
        for comment in self.comments.list_for_post(post.id):
            if comment.parent_id is None:
                threads[comment.id] = CommentThread(comment, self._can_remove(viewer, post, comment))
            else:
                replies.append(comment)
        for reply in replies:
            parent = threads.get(reply.parent_id)
            if parent is not None and not reply.is_removed:
                parent.replies.append(CommentThread(reply, self._can_remove(viewer, post, reply)))
        # A removed comment stays only as a placeholder above replies that are still visible.
        visible = [thread for thread in threads.values() if not thread.comment.is_removed or thread.replies]
        count = sum(not thread.comment.is_removed for thread in visible) + sum(len(thread.replies) for thread in visible)
        return StoryEngagement(
            post=post,
            like_count=self.likes.count(post.id),
            liked_by_me=viewer is not None and self.likes.find(post.id, viewer.id) is not None,
            comment_count=count,
            threads=visible,
        )

    # ---------- likes ----------

    def like(self, slug: str, user: User) -> StoryEngagement:
        post = self._story(slug)
        if post.author_user_id == user.id:
            raise ApplicationError('You can’t like your own story.', 403)
        if self.likes.find(post.id, user.id) is None:
            self.uow.add(StoryLike(post_id=post.id, user_id=user.id))
            try:
                self.uow.commit()
            except Exception:
                # Two taps at once: the unique constraint keeps one like.
                self.uow.rollback()
                if self.likes.find(post.id, user.id) is None:
                    raise
        return self.engagement(slug, user)

    def unlike(self, slug: str, user: User) -> StoryEngagement:
        post = self._story(slug)
        existing = self.likes.find(post.id, user.id)
        if existing is not None:
            self.uow.delete(existing)
            self.uow.commit()
        return self.engagement(slug, user)

    # ---------- comments ----------

    def add_comment(self, slug: str, user: User, body: str, parent_id: int | None = None) -> StoryEngagement:
        post = self._story(slug)
        text = clean_comment(body)
        if not text:
            raise ApplicationError('Write something before posting.', 422)
        if len(text) > MAX_COMMENT_LENGTH:
            raise ApplicationError(f'Keep comments under {MAX_COMMENT_LENGTH} characters.', 422)

        if parent_id is not None:
            parent = self.comments.get(parent_id)
            if parent is None or parent.post_id != post.id or parent.is_removed:
                raise ApplicationError('That comment is no longer available to reply to.', 422)
            # Replies stay one level deep: a reply to a reply joins the same thread.
            parent_id = parent.parent_id or parent.id

        if self.comments.count_by_user_since(user.id, self.now() - COMMENT_WINDOW) >= COMMENT_BURST:
            raise ApplicationError('You’re commenting quickly. Wait a few minutes and try again.', 429)

        self.uow.add(StoryComment(post_id=post.id, user_id=user.id, parent_id=parent_id, body=text, created_at=self.now()))
        self.uow.commit()
        return self.engagement(slug, user)

    def remove_comment(self, comment_id: int, user: User) -> None:
        comment = self.comments.get(comment_id)
        if comment is None or comment.is_removed:
            raise ApplicationError('Comment not found', 404)
        if not self._can_remove(user, comment.post, comment):
            raise ApplicationError('You can only remove your own comments.', 403)
        comment.body = ''
        comment.removed_at = self.now()
        comment.removed_by_user_id = user.id
        if user.role == UserRole.ADMIN and user.id != comment.user_id:
            self.audit.add(
                user.id,
                'comment.removed',
                comment.user_id,
                {'comment_id': comment.id, 'story': comment.post.title},
            )
        self.uow.commit()

    # ---------- admin ----------

    def admin_comments(self, *, removed: bool | None = None) -> list[StoryComment]:
        return self.comments.list_recent(removed=removed)
