"""HTTP adapter for story likes and comments (mounted under /blogs)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.clock import to_utc_datetime
from app.core.errors import ApplicationError
from app.domain.models import BlogPost, StoryComment, User, UserRole
from app.features.auth.dependencies import get_current_user, get_optional_user, require_admin
from app.features.engagement.schemas import AdminCommentResponse, CommentAuthor, CommentCreateRequest, CommentResponse, EngagementResponse
from app.features.engagement.service import CommentThread, EngagementService, StoryEngagement
from app.features.engagement.wiring import get_engagement_service

router = APIRouter()
admin_router = APIRouter()


def _fail(error: ApplicationError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.detail)


def _public_name(user: User, post: BlogPost) -> str:
    """Story authors are already public by full name; other readers show first name and initial."""
    if user.id == post.author_user_id:
        return user.full_name
    parts = user.full_name.split()
    if len(parts) < 2:
        return user.full_name
    return f'{parts[0]} {parts[-1][0]}.'


def _author(comment: StoryComment, post: BlogPost) -> CommentAuthor | None:
    if comment.is_removed or comment.author is None:
        return None
    label = None
    if comment.user_id == post.author_user_id:
        label = 'Story author'
    elif comment.author.role == UserRole.ADMIN:
        label = 'YatraOne team'
    return CommentAuthor(name=_public_name(comment.author, post), label=label)


def _comment(thread: CommentThread, post: BlogPost) -> CommentResponse:
    comment = thread.comment
    return CommentResponse(
        id=comment.id,
        body=None if comment.is_removed else comment.body,
        removed=comment.is_removed,
        author=_author(comment, post),
        created_at=to_utc_datetime(comment.created_at),
        can_remove=thread.can_remove,
        replies=[_comment(reply, post) for reply in thread.replies],
    )


def _present(result: StoryEngagement) -> EngagementResponse:
    return EngagementResponse(
        like_count=result.like_count,
        liked_by_me=result.liked_by_me,
        comment_count=result.comment_count,
        comments=[_comment(thread, result.post) for thread in result.threads],
    )


@router.get('/posts/{slug}/engagement', response_model=EngagementResponse)
def get_engagement(
    slug: str,
    viewer: User | None = Depends(get_optional_user),
    service: EngagementService = Depends(get_engagement_service),
) -> EngagementResponse:
    try:
        return _present(service.engagement(slug, viewer))
    except ApplicationError as error:
        raise _fail(error) from error


@router.put('/posts/{slug}/like', response_model=EngagementResponse)
def like_story(
    slug: str,
    current_user: User = Depends(get_current_user),
    service: EngagementService = Depends(get_engagement_service),
) -> EngagementResponse:
    try:
        return _present(service.like(slug, current_user))
    except ApplicationError as error:
        raise _fail(error) from error


@router.delete('/posts/{slug}/like', response_model=EngagementResponse)
def unlike_story(
    slug: str,
    current_user: User = Depends(get_current_user),
    service: EngagementService = Depends(get_engagement_service),
) -> EngagementResponse:
    try:
        return _present(service.unlike(slug, current_user))
    except ApplicationError as error:
        raise _fail(error) from error


@router.post('/posts/{slug}/comments', response_model=EngagementResponse, status_code=status.HTTP_201_CREATED)
def add_comment(
    slug: str,
    payload: CommentCreateRequest,
    current_user: User = Depends(get_current_user),
    service: EngagementService = Depends(get_engagement_service),
) -> EngagementResponse:
    try:
        return _present(service.add_comment(slug, current_user, payload.body, payload.parent_id))
    except ApplicationError as error:
        raise _fail(error) from error


@router.delete('/comments/{comment_id}', status_code=status.HTTP_204_NO_CONTENT)
def remove_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user),
    service: EngagementService = Depends(get_engagement_service),
) -> None:
    try:
        service.remove_comment(comment_id, current_user)
    except ApplicationError as error:
        raise _fail(error) from error


# ---------- admin (mounted at /admin/stories) ----------


@admin_router.get('/comments', response_model=list[AdminCommentResponse])
def admin_comments(
    removed: bool | None = Query(default=None),
    _: User = Depends(require_admin),
    service: EngagementService = Depends(get_engagement_service),
) -> list[AdminCommentResponse]:
    return [
        AdminCommentResponse(
            id=comment.id,
            body=None if comment.is_removed else comment.body,
            removed=comment.is_removed,
            removed_at=to_utc_datetime(comment.removed_at),
            is_reply=comment.parent_id is not None,
            author_name=comment.author.full_name,
            author_email=comment.author.email,
            author_role=comment.author.role.value,
            story_title=comment.post.title,
            story_slug=comment.post.slug,
            created_at=to_utc_datetime(comment.created_at),
        )
        for comment in service.admin_comments(removed=removed)
    ]
