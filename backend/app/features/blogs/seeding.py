"""Loading YatraOne guides and local test storyteller accounts into the database."""

import secrets
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import get_settings
from app.features.blogs.guides_content import GUIDES
from app.features.blogs.media_storage import media_root
from app.adapters.security.password_hasher import hash_password
from app.domain.models import (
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


def sync_guides(db: Session) -> tuple[int, int]:
    """Creates or updates the must-visit guides. Admin visibility choices are kept.

    Returns (created, updated).
    """
    adopt_former_samples(db)
    created = updated = 0
    now = datetime.now(timezone.utc)
    for offset, guide in enumerate(GUIDES):
        post = db.query(BlogPost).filter(BlogPost.slug == guide.slug).one_or_none()
        if post is None:
            post = BlogPost(
                slug=guide.slug,
                kind=BlogPostKind.GUIDE,
                author_user_id=None,
                status=BlogPostStatus.PUBLISHED,
                is_hidden=False,
                is_sample=False,
                # Spread publish times so the list keeps the catalog order.
                published_at=now - timedelta(minutes=offset),
            )
            db.add(post)
            created += 1
        else:
            updated += 1
        post.title = guide.title
        post.excerpt = guide.excerpt
        post.body = guide.body
        post.destination_slug = guide.destination_slug
        post.place_slug = guide.place_slug
        post.photo_assets = ','.join(guide.photos)
    db.commit()
    return created, updated


# Early development databases held two placeholder stories. They are now YatraOne guides:
# the rows are updated in place so their media and links are kept.
FORMER_SAMPLE_GUIDES = {
    'bhaktapur': 'guide-bhaktapur-evening',
    'pokhara': 'guide-phewa-lake-morning',
}


def adopt_former_samples(db: Session) -> int:
    """Turns old placeholder stories into the matching YatraOne guides. Returns how many."""
    adopted = 0
    admin = db.query(User).filter(User.role == UserRole.ADMIN).order_by(User.id).first()
    for post in db.query(BlogPost).filter(BlogPost.is_sample.is_(True)).order_by(BlogPost.id).all():
        slug = FORMER_SAMPLE_GUIDES.get(post.destination_slug or '')
        if slug is None or db.query(BlogPost).filter(BlogPost.slug == slug).count():
            continue
        post.slug = slug
        post.kind = BlogPostKind.GUIDE
        post.author_user_id = None
        post.is_sample = False
        for item in post.media:
            if admin is not None:
                item.owner_user_id = admin.id  # guides have no author; keep media off test accounts
            if item.kind == BlogMediaKind.VIDEO:
                item.caption = GUIDE_VIDEO_CAPTION
        adopted += 1
    db.flush()
    return adopted


SAMPLE_PASSWORD = 'Storyteller@2026'

SAMPLE_BLOGGERS = (
    {
        'full_name': 'Asha Sample',
        'email': 'asha.storyteller@example.com',
        'home_base': 'Sample account',
        'status': BloggerStatus.APPROVED,
    },
    {
        'full_name': 'Bikash Sample',
        'email': 'bikash.storyteller@example.com',
        'home_base': 'Sample account',
        'status': BloggerStatus.APPROVED,
    },
    {
        'full_name': 'Chandra Sample',
        'email': 'chandra.storyteller@example.com',
        'home_base': 'Sample account',
        'status': BloggerStatus.PENDING,
    },
    {
        'full_name': 'Dawa Sample',
        'email': 'dawa.storyteller@example.com',
        'home_base': 'Sample account',
        'status': BloggerStatus.PENDING,
    },
)


def seed_sample_bloggers(db: Session) -> list[str]:
    """Adds storyteller accounts for testing admin approval locally. They publish nothing.

    Existing accounts are left alone.

    Refuses to run outside development, so sample accounts never reach a real site.
    """
    settings = get_settings()
    if settings.environment.lower() != 'development':
        raise RuntimeError('Sample storytellers can only be created when APP_ENV=development.')

    now = datetime.now(timezone.utc)
    created: list[str] = []
    for sample in SAMPLE_BLOGGERS:
        if db.query(User).filter(User.email == sample['email']).one_or_none() is not None:
            continue
        user = User(
            full_name=sample['full_name'],
            email=sample['email'],
            password_hash=hash_password(SAMPLE_PASSWORD),
            role=UserRole.BLOGGER,
            is_active=True,
            consent_at=now,
            email_verified_at=now,
        )
        db.add(user)
        db.flush()
        db.add(BloggerProfile(user_id=user.id, status=sample['status'], home_base=sample['home_base']))
        created.append(sample['email'])
    db.commit()
    return created


# A 10-second clip panning across three bundled photos of Bhaktapur, shown on the
# Bhaktapur evening guide. The photographers are credited on the site's Photo credits page.
GUIDE_VIDEO = Path(__file__).parent / 'sample_media' / 'bhaktapur-walk.mp4'
GUIDE_VIDEO_POST = 'guide-bhaktapur-evening'
GUIDE_VIDEO_CAPTION = 'Bhaktapur Durbar Square, Pottery Square and the Nyatapola Temple'


def attach_guide_video(db: Session) -> bool:
    """Adds the Bhaktapur clip to its guide once, owned by an admin. Returns True when added."""
    post = db.query(BlogPost).filter(BlogPost.slug == GUIDE_VIDEO_POST).one_or_none()
    owner = db.query(User).filter(User.role == UserRole.ADMIN).order_by(User.id).first()
    if post is None or owner is None or not GUIDE_VIDEO.is_file():
        return False
    if any(item.kind == BlogMediaKind.VIDEO for item in post.media):
        return False

    storage_name = f'{secrets.token_hex(16)}.mp4'
    target = media_root() / storage_name
    shutil.copyfile(GUIDE_VIDEO, target)
    try:
        db.add(
            BlogMedia(
                owner_user_id=owner.id,
                post_id=post.id,
                kind=BlogMediaKind.VIDEO,
                storage_name=storage_name,
                content_type='video/mp4',
                size_bytes=target.stat().st_size,
                caption=GUIDE_VIDEO_CAPTION,
                position=len(post.media),
                is_cover=False,
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        target.unlink(missing_ok=True)
        raise
    return True
