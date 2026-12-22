"""HTTP routes for blogs. Business rules live in BlogService."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user, get_db, require_admin
from app.application.exceptions import ApplicationError
from app.features.blogs import media_storage, presenters
from app.features.blogs.repository import BlogRepository
from app.features.blogs.schemas import (
    AdminBloggerResponse,
    AdminBlogPostResponse,
    BlogAdminSummaryResponse,
    BloggerProfileResponse,
    BloggerProfileUpdateRequest,
    BloggerReviewRequest,
    BlogListResponse,
    BlogMediaResponse,
    BlogPostDetailResponse,
    BlogPostWriteRequest,
    MyBlogPostResponse,
    PostVisibilityRequest,
    PublicBloggerResponse,
)
from app.features.blogs.service import BlogService
from app.models import BloggerStatus, BlogPostKind, BlogPostStatus, User

router = APIRouter()
admin_router = APIRouter()


def get_blog_service(db: Session = Depends(get_db)) -> BlogService:
    return BlogService(db)


def _fail(error: ApplicationError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.detail)


# ---------- public ----------


@router.get('', response_model=BlogListResponse)
def list_posts(
    destination: str | None = Query(default=None, max_length=80),
    kind: BlogPostKind | None = None,
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=24, ge=1, le=60),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> BlogListResponse:
    items, total = BlogRepository(db).list_public(
        destination_slug=destination,
        kind=kind,
        search=q.strip() if q else None,
        limit=limit,
        offset=offset,
    )
    return BlogListResponse(items=[presenters.post_summary(post) for post in items], total=total)


@router.get('/posts/{slug}', response_model=BlogPostDetailResponse)
def get_post(slug: str, service: BlogService = Depends(get_blog_service)) -> BlogPostDetailResponse:
    try:
        return presenters.post_detail(service.public_post(slug))
    except ApplicationError as error:
        raise _fail(error) from error


@router.get('/authors/{user_id}', response_model=PublicBloggerResponse)
def get_author(user_id: int, service: BlogService = Depends(get_blog_service)) -> PublicBloggerResponse:
    try:
        profile, posts = service.public_author(user_id)
    except ApplicationError as error:
        raise _fail(error) from error
    return PublicBloggerResponse(
        id=profile.user_id,
        full_name=profile.full_name,
        bio=profile.bio,
        home_base=profile.home_base,
        joined_at=profile.created_at,
        posts=[presenters.post_summary(post) for post in posts],
    )


@router.get('/media/{storage_name}')
def get_media_file(storage_name: str, request: Request) -> Response:
    path = media_storage.resolve(storage_name)
    if path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='File not found')
    size = media_storage.file_size(path)
    headers = {
        'Accept-Ranges': 'bytes',
        'Cache-Control': 'public, max-age=31536000, immutable',
        'X-Content-Type-Options': 'nosniff',
        'Content-Disposition': 'inline',
    }
    media_type = media_storage.content_type_for(storage_name)
    requested = request.headers.get('range')
    byte_range = media_storage.parse_range(requested, size)
    if requested and byte_range is None:
        return Response(status_code=416, headers={'Content-Range': f'bytes */{size}'})
    start, end = byte_range or (0, size - 1)
    headers['Content-Length'] = str(end - start + 1)
    if byte_range is not None:
        headers['Content-Range'] = f'bytes {start}-{end}/{size}'
    return StreamingResponse(
        media_storage.read_range(path, start, end),
        status_code=206 if byte_range is not None else 200,
        media_type=media_type,
        headers=headers,
    )


# ---------- signed-in storyteller ----------


def _my_profile_response(service: BlogService, user: User) -> BloggerProfileResponse:
    profile = service.profile_for(user)
    counts = service.repo.post_counts_by_author([user.id]).get(user.id, {})
    return presenters.blogger_profile(profile, counts.get(BlogPostStatus.PUBLISHED.value, 0))


@router.get('/me/profile', response_model=BloggerProfileResponse)
def my_profile(
    current_user: User = Depends(get_current_user),
    service: BlogService = Depends(get_blog_service),
) -> BloggerProfileResponse:
    try:
        return _my_profile_response(service, current_user)
    except ApplicationError as error:
        raise _fail(error) from error


@router.patch('/me/profile', response_model=BloggerProfileResponse)
def update_my_profile(
    payload: BloggerProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: BlogService = Depends(get_blog_service),
) -> BloggerProfileResponse:
    try:
        service.update_profile(current_user, payload)
        return _my_profile_response(service, current_user)
    except ApplicationError as error:
        raise _fail(error) from error


@router.get('/me/posts', response_model=list[MyBlogPostResponse])
def my_posts(
    current_user: User = Depends(get_current_user),
    service: BlogService = Depends(get_blog_service),
) -> list[MyBlogPostResponse]:
    try:
        return [presenters.my_post(post) for post in service.my_posts(current_user)]
    except ApplicationError as error:
        raise _fail(error) from error


@router.get('/me/posts/{post_id}', response_model=MyBlogPostResponse)
def my_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    service: BlogService = Depends(get_blog_service),
) -> MyBlogPostResponse:
    try:
        return presenters.my_post(service.my_post(current_user, post_id))
    except ApplicationError as error:
        raise _fail(error) from error


@router.post('/me/posts', response_model=MyBlogPostResponse, status_code=status.HTTP_201_CREATED)
def create_post(
    payload: BlogPostWriteRequest,
    current_user: User = Depends(get_current_user),
    service: BlogService = Depends(get_blog_service),
) -> MyBlogPostResponse:
    try:
        return presenters.my_post(service.create_post(current_user, payload))
    except ApplicationError as error:
        raise _fail(error) from error


@router.put('/me/posts/{post_id}', response_model=MyBlogPostResponse)
def update_post(
    post_id: int,
    payload: BlogPostWriteRequest,
    current_user: User = Depends(get_current_user),
    service: BlogService = Depends(get_blog_service),
) -> MyBlogPostResponse:
    try:
        return presenters.my_post(service.update_post(current_user, post_id, payload))
    except ApplicationError as error:
        raise _fail(error) from error


@router.delete('/me/posts/{post_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    service: BlogService = Depends(get_blog_service),
) -> Response:
    try:
        service.delete_post(current_user, post_id)
    except ApplicationError as error:
        raise _fail(error) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post('/me/media', response_model=BlogMediaResponse, status_code=status.HTTP_201_CREATED)
def upload_media(
    file: UploadFile = File(...),
    caption: str | None = Form(default=None, max_length=200),
    current_user: User = Depends(get_current_user),
    service: BlogService = Depends(get_blog_service),
) -> BlogMediaResponse:
    try:
        return presenters.media_response(service.upload_media(current_user, file.file, caption))
    except ApplicationError as error:
        raise _fail(error) from error
    finally:
        file.file.close()


@router.delete('/me/media/{media_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_media(
    media_id: int,
    current_user: User = Depends(get_current_user),
    service: BlogService = Depends(get_blog_service),
) -> Response:
    try:
        service.delete_media(current_user, media_id)
    except ApplicationError as error:
        raise _fail(error) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- admin (mounted at /admin/blogs) ----------


@admin_router.get('/summary', response_model=BlogAdminSummaryResponse)
def admin_summary(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> BlogAdminSummaryResponse:
    repo = BlogRepository(db)
    return BlogAdminSummaryResponse(bloggers_by_status=repo.profile_counts(), **repo.post_summary_counts())


@admin_router.get('/bloggers', response_model=list[AdminBloggerResponse])
def admin_bloggers(
    status_filter: BloggerStatus | None = Query(default=None, alias='status'),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminBloggerResponse]:
    repo = BlogRepository(db)
    profiles = repo.list_profiles(status_filter)
    counts = repo.post_counts_by_author([profile.user_id for profile in profiles])
    return [presenters.admin_blogger(profile, counts.get(profile.user_id, {})) for profile in profiles]


@admin_router.patch('/bloggers/{user_id}', response_model=AdminBloggerResponse)
def admin_review_blogger(
    user_id: int,
    payload: BloggerReviewRequest,
    current_admin: User = Depends(require_admin),
    service: BlogService = Depends(get_blog_service),
) -> AdminBloggerResponse:
    try:
        profile = service.review_blogger(current_admin, user_id, payload.status)
    except ApplicationError as error:
        raise _fail(error) from error
    counts = service.repo.post_counts_by_author([user_id]).get(user_id, {})
    return presenters.admin_blogger(profile, counts)


@admin_router.get('/posts', response_model=list[AdminBlogPostResponse])
def admin_posts(
    kind: BlogPostKind | None = None,
    hidden: bool | None = None,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminBlogPostResponse]:
    return [presenters.admin_post(post) for post in BlogRepository(db).list_for_admin(kind=kind, hidden=hidden)]


@admin_router.patch('/posts/{post_id}/visibility', response_model=AdminBlogPostResponse)
def admin_set_visibility(
    post_id: int,
    payload: PostVisibilityRequest,
    _: User = Depends(require_admin),
    service: BlogService = Depends(get_blog_service),
) -> AdminBlogPostResponse:
    try:
        return presenters.admin_post(service.set_post_hidden(post_id, payload.hidden))
    except ApplicationError as error:
        raise _fail(error) from error
