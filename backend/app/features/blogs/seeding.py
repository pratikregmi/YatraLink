"""Loading YatraLink guides and local sample storytellers into the database."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import get_settings
from app.features.blogs.guides_content import GUIDES
from app.infrastructure.security.password_hasher import hash_password
from app.models import BloggerProfile, BloggerStatus, BlogPost, BlogPostKind, BlogPostStatus, User, UserRole


def sync_guides(db: Session) -> tuple[int, int]:
    """Creates or updates the must-visit guides. Admin visibility choices are kept.

    Returns (created, updated).
    """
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


SAMPLE_PASSWORD = 'Storyteller@2026'

SAMPLE_BLOGGERS = (
    {
        'full_name': 'Asha Sample',
        'email': 'asha.storyteller@example.com',
        'home_base': 'Sample account',
        'status': BloggerStatus.APPROVED,
        'post': {
            'title': 'Sample story: an evening in Bhaktapur',
            'destination_slug': 'bhaktapur',
            'place_slug': 'nyatapola-temple',
            'photos': 'nyatapola-temple,pottery-square',
            'body': (
                'This is a sample story created for testing YatraLink. It shows how a traveler’s post '
                'looks with photos, headings and lists.\n\n'
                '## What a real story could include\n'
                '- The places you visited and what you saw there.\n'
                '- Tips for other travelers.\n'
                '- Your own photos and short videos.\n\n'
                'Real stories are written by approved storytellers and appear here once published.'
            ),
        },
    },
    {
        'full_name': 'Bikash Sample',
        'email': 'bikash.storyteller@example.com',
        'home_base': 'Sample account',
        'status': BloggerStatus.APPROVED,
        'post': {
            'title': 'Sample story: a morning by Phewa Lake',
            'destination_slug': 'pokhara',
            'place_slug': 'phewa-lake',
            'photos': 'pokhara,world-peace-pagoda',
            'body': (
                'This is a sample story created for testing YatraLink. Storytellers can write about '
                'any destination in Nepal, add photos and videos, and save drafts before publishing.\n\n'
                '## Try it yourself\n'
                'Sign in as a storyteller, wait for admin approval, then use “Write a story”.'
            ),
        },
    },
    {
        'full_name': 'Chandra Sample',
        'email': 'chandra.storyteller@example.com',
        'home_base': 'Sample account',
        'status': BloggerStatus.PENDING,
        'post': None,
    },
    {
        'full_name': 'Dawa Sample',
        'email': 'dawa.storyteller@example.com',
        'home_base': 'Sample account',
        'status': BloggerStatus.PENDING,
        'post': None,
    },
)


def seed_sample_bloggers(db: Session) -> list[str]:
    """Adds clearly labelled sample storytellers for local testing. Existing accounts are left alone.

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
        post = sample['post']
        if post is not None:
            db.add(
                BlogPost(
                    slug=f"sample-{post['destination_slug']}-{user.id}",
                    kind=BlogPostKind.STORY,
                    title=post['title'],
                    excerpt='A sample post created for testing, showing how traveler stories look on YatraLink.',
                    body=post['body'],
                    destination_slug=post['destination_slug'],
                    place_slug=post['place_slug'],
                    author_user_id=user.id,
                    status=BlogPostStatus.PUBLISHED,
                    is_hidden=False,
                    is_sample=True,
                    photo_assets=post['photos'],
                    published_at=now,
                ),
            )
        created.append(sample['email'])
    db.commit()
    return created
