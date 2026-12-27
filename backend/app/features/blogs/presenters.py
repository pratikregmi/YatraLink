"""Turns blog models into API responses."""

from app.config import get_settings
from app.features.blogs.schemas import (
    AdminBloggerResponse,
    AdminBlogPostResponse,
    BlogAuthorResponse,
    BloggerProfileResponse,
    BlogMediaResponse,
    BlogPostDetailResponse,
    BlogPostSummaryResponse,
    MyBlogPostResponse,
    ReviewBlogPostResponse,
)
from app.features.explore.catalog import DESTINATIONS_BY_SLUG
from app.domain.models import BloggerProfile, BlogMedia, BlogMediaKind, BlogPost, BlogPostStatus, User, UserRole

SAMPLE_EMAIL_DOMAIN = '@example.com'


def media_url(storage_name: str) -> str:
    return f'{get_settings().api_v1_prefix}/blogs/media/{storage_name}'


def media_response(media: BlogMedia) -> BlogMediaResponse:
    return BlogMediaResponse(
        id=media.id,
        kind=media.kind,
        url=media_url(media.storage_name),
        content_type=media.content_type,
        size_bytes=media.size_bytes,
        caption=media.caption,
        is_cover=media.is_cover,
        attached=media.post_id is not None,
    )


def _names(post: BlogPost) -> tuple[str | None, str | None]:
    destination = DESTINATIONS_BY_SLUG.get(post.destination_slug or '')
    if destination is None:
        return None, None
    place = next((item for item in destination.places if item.slug == post.place_slug), None)
    return destination.name, place.name if place else None


def writer_type(user: User) -> str:
    """Plain description of who wrote a story. Not a trust or verification label."""
    if user.role == UserRole.TOURIST:
        return 'traveler'
    if user.role in (UserRole.LOCAL_GUIDE, UserRole.PROVIDER):
        return 'local_guide'
    return 'storyteller'


def _author(post: BlogPost) -> BlogAuthorResponse | None:
    if post.author is None:
        return None
    profile = post.author.blogger_profile
    return BlogAuthorResponse(
        id=post.author.id,
        full_name=post.author.full_name,
        home_base=profile.home_base if profile else None,
        bio=profile.bio if profile else None,
        writer_type=writer_type(post.author),
    )


def _summary_fields(post: BlogPost) -> dict:
    destination_name, place_name = _names(post)
    media = list(post.media)
    cover = next((item for item in media if item.is_cover), None) or next(
        (item for item in media if item.kind == BlogMediaKind.IMAGE), None,
    )
    words = len(post.body.split())
    return {
        'id': post.id,
        'slug': post.slug,
        'kind': post.kind,
        'title': post.title,
        'excerpt': post.excerpt,
        'destination_slug': post.destination_slug,
        'destination_name': destination_name,
        'place_slug': post.place_slug,
        'place_name': place_name,
        'author': _author(post),
        'photo_assets': post.asset_keys,
        'cover_media': media_response(cover) if cover else None,
        'has_video': any(item.kind == BlogMediaKind.VIDEO for item in media),
        'photo_count': sum(1 for item in media if item.kind == BlogMediaKind.IMAGE) + len(post.asset_keys),
        'reading_minutes': max(1, round(words / 200)),
        'is_sample': post.is_sample,
        'published_at': post.published_at if post.status == BlogPostStatus.PUBLISHED else None,
    }


def post_summary(post: BlogPost) -> BlogPostSummaryResponse:
    return BlogPostSummaryResponse(**_summary_fields(post))


def post_detail(post: BlogPost) -> BlogPostDetailResponse:
    return BlogPostDetailResponse(
        **_summary_fields(post),
        body=post.body,
        media=[media_response(item) for item in post.media],
    )


def my_post(post: BlogPost) -> MyBlogPostResponse:
    return MyBlogPostResponse(
        **_summary_fields(post),
        body=post.body,
        media=[media_response(item) for item in post.media],
        status=post.status,
        is_hidden=post.is_hidden,
        created_at=post.created_at,
        updated_at=post.updated_at,
        needs_review=post.author is not None and writer_type(post.author) != 'storyteller',
        submitted_at=post.submitted_at,
        reviewed_at=post.reviewed_at,
        review_note=post.review_note,
    )


def admin_post(post: BlogPost) -> AdminBlogPostResponse:
    profile = post.author.blogger_profile if post.author is not None else None
    return AdminBlogPostResponse(
        **_summary_fields(post),
        status=post.status,
        is_hidden=post.is_hidden,
        author_email=post.author.email if post.author is not None else None,
        author_status=profile.status if profile else None,
    )


def review_post(post: BlogPost) -> ReviewBlogPostResponse:
    return ReviewBlogPostResponse(
        **admin_post(post).model_dump(),
        body=post.body,
        media=[media_response(item) for item in post.media],
        submitted_at=post.submitted_at,
        was_published_before=post.published_at is not None,
    )


def _profile_fields(profile: BloggerProfile, published_count: int) -> dict:
    return {
        'user_id': profile.user_id,
        'full_name': profile.full_name,
        'status': profile.status,
        'bio': profile.bio,
        'home_base': profile.home_base,
        'created_at': profile.created_at,
        'reviewed_at': profile.reviewed_at,
        'published_count': published_count,
    }


def blogger_profile(profile: BloggerProfile, published_count: int) -> BloggerProfileResponse:
    return BloggerProfileResponse(**_profile_fields(profile, published_count))


def admin_blogger(profile: BloggerProfile, counts: dict[str, int]) -> AdminBloggerResponse:
    user = profile.user
    return AdminBloggerResponse(
        **_profile_fields(profile, counts.get(BlogPostStatus.PUBLISHED.value, 0)),
        email=user.email,
        email_verified=user.email_verified_at is not None,
        is_active=user.is_active,
        is_sample=user.email.endswith(SAMPLE_EMAIL_DOMAIN),
        draft_count=counts.get(BlogPostStatus.DRAFT.value, 0),
    )
