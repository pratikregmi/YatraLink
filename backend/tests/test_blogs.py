import os
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.adapters.persistence.database import SessionLocal
from app.features.blogs.guides_content import GUIDES
from app.features.blogs.media_storage import parse_range, sniff
from app.features.blogs import seeding
from app.features.blogs.seeding import attach_guide_video, seed_sample_bloggers, sync_guides
from app.adapters.mail.mailer import MemoryMailer
from app.main import app
from app.domain.models import BlogMediaKind, BlogPost, BlogPostKind, BlogPostStatus, User
from tests.test_admin_and_guides import PASSWORD, admin_headers, session

client = TestClient(app)

JPEG = b'\xff\xd8\xff\xe0' + b'\x00\x10JFIF' + os.urandom(2048)
MP4 = b'\x00\x00\x00\x18ftypmp42' + os.urandom(4096)


def approved_blogger(name: str = 'Story Teller') -> tuple[dict[str, str], int, str]:
    headers, email = session('blogger', name)
    admin = admin_headers()
    user_id = client.get('/api/v1/auth/me', headers=headers).json()['id']
    response = client.patch(f'/api/v1/admin/blogs/bloggers/{user_id}', json={'status': 'approved'}, headers=admin)
    assert response.status_code == 200, response.text
    return headers, user_id, email


def upload(headers, content: bytes, name: str = 'photo.jpg', caption: str | None = None):
    data = {'caption': caption} if caption else None
    return client.post('/api/v1/blogs/me/media', files={'file': (name, content, 'application/octet-stream')}, data=data, headers=headers)


def story(**overrides) -> dict:
    payload = {
        'title': 'Sunrise over the hills',
        'body': 'We walked up before dawn and watched the light reach the snow peaks one by one. It was cold and quiet.',
        'destination_slug': 'nagarkot',
        'place_slug': 'nagarkot-view-tower',
        'publish': True,
    }
    payload.update(overrides)
    return payload


def media_path(url: str) -> Path:
    return Path(get_settings().media_root) / url.rsplit('/', 1)[-1]


def test_blogger_signup_starts_pending_and_has_its_own_login() -> None:
    headers, email = session('blogger', 'New Writer')
    profile = client.get('/api/v1/blogs/me/profile', headers=headers)
    assert profile.status_code == 200
    assert profile.json()['status'] == 'pending'
    assert client.get('/api/v1/auth/me', headers=headers).json()['role'] == 'BLOGGER'

    wrong_door = client.post('/api/v1/auth/tourist/login', json={'email': email, 'password': PASSWORD})
    assert wrong_door.status_code == 401
    assert 'storyteller' in wrong_door.json()['detail']


def test_pending_blogger_cannot_write_or_upload() -> None:
    headers, _ = session('blogger', 'Waiting Writer')
    assert client.post('/api/v1/blogs/me/posts', json=story(), headers=headers).status_code == 403
    response = upload(headers, JPEG)
    assert response.status_code == 403
    assert 'approval' in response.json()['detail']


def test_other_roles_cannot_use_blogger_endpoints() -> None:
    headers, _ = session('tourist', 'Just Traveling')
    # Travelers can write stories (see test_story_review.py) but have no storyteller profile.
    assert client.get('/api/v1/blogs/me/profile', headers=headers).status_code == 403
    assert client.get('/api/v1/admin/blogs/bloggers', headers=headers).status_code == 403
    admin = admin_headers()
    assert client.get('/api/v1/blogs/me/posts', headers=admin).status_code == 403
    assert client.post('/api/v1/blogs/me/posts', json=story(), headers=admin).status_code == 403


def test_approval_emails_the_blogger() -> None:
    headers, email = session('blogger', 'Mailed Writer')
    user_id = client.get('/api/v1/auth/me', headers=headers).json()['id']
    MemoryMailer.outbox.clear()
    response = client.patch(f'/api/v1/admin/blogs/bloggers/{user_id}', json={'status': 'approved'}, headers=admin_headers())
    assert response.status_code == 200
    assert response.json()['status'] == 'approved'
    assert any(message.recipient == email and 'publish' in message.subject for message in MemoryMailer.outbox)


def test_upload_checks_file_contents() -> None:
    headers, _, _ = approved_blogger()
    fake = upload(headers, b'<html>not an image</html>', name='evil.jpg')
    assert fake.status_code == 415

    photo = upload(headers, JPEG, caption='  Prayer flags  ')
    assert photo.status_code == 201, photo.text
    body = photo.json()
    assert body['kind'] == 'image'
    assert body['content_type'] == 'image/jpeg'
    assert body['caption'] == 'Prayer flags'
    assert body['url'].startswith('/api/v1/blogs/media/')
    assert media_path(body['url']).read_bytes() == JPEG

    video = upload(headers, MP4, name='clip.mp4')
    assert video.status_code == 201
    assert video.json()['kind'] == 'video'


def test_upload_size_limit(monkeypatch) -> None:
    headers, _, _ = approved_blogger()
    root = Path(get_settings().media_root)
    before = set(root.iterdir())
    monkeypatch.setattr(get_settings(), 'max_image_upload_mb', 0)
    response = upload(headers, JPEG)
    assert response.status_code == 413
    assert set(root.iterdir()) == before


def test_publish_story_with_media_and_read_it_publicly() -> None:
    headers, user_id, _ = approved_blogger('Maya Writer')
    photo = upload(headers, JPEG, caption='Morning light').json()
    second = upload(headers, JPEG).json()
    video = upload(headers, MP4, name='clip.mp4').json()

    created = client.post(
        '/api/v1/blogs/me/posts',
        json=story(media_ids=[photo['id'], video['id'], second['id']], cover_media_id=second['id']),
        headers=headers,
    )
    assert created.status_code == 201, created.text
    post = created.json()
    assert post['status'] == 'published'
    assert post['slug'].startswith('sunrise-over-the-hills-')
    assert [item['id'] for item in post['media']] == [photo['id'], video['id'], second['id']]
    assert post['cover_media']['id'] == second['id']
    assert post['has_video'] is True
    assert post['excerpt'].startswith('We walked up before dawn')

    public = client.get(f"/api/v1/blogs/posts/{post['slug']}")
    assert public.status_code == 200
    assert public.json()['author']['full_name'] == 'Maya Writer'
    assert public.json()['place_name'] == 'Nagarkot viewpoint'

    listed = client.get('/api/v1/blogs', params={'destination': 'nagarkot', 'kind': 'story'}).json()
    assert post['slug'] in {item['slug'] for item in listed['items']}

    author = client.get(f'/api/v1/blogs/authors/{user_id}').json()
    assert [item['slug'] for item in author['posts']] == [post['slug']]

    file_response = client.get(photo['url'])
    assert file_response.status_code == 200
    assert file_response.headers['content-type'] == 'image/jpeg'
    assert file_response.headers['x-content-type-options'] == 'nosniff'
    partial = client.get(video['url'], headers={'Range': 'bytes=0-99'})
    assert partial.status_code == 206
    assert partial.headers['content-range'] == f'bytes 0-99/{len(MP4)}'
    assert partial.content == MP4[:100]
    assert client.get('/api/v1/blogs/media/../../yatraone.db').status_code == 404


def test_drafts_stay_private_and_location_is_validated() -> None:
    headers, _, _ = approved_blogger()
    draft = client.post('/api/v1/blogs/me/posts', json=story(publish=False), headers=headers).json()
    assert draft['status'] == 'draft'
    assert client.get(f"/api/v1/blogs/posts/{draft['slug']}").status_code == 404
    mine = client.get('/api/v1/blogs/me/posts', headers=headers).json()
    assert draft['id'] in {item['id'] for item in mine}

    wrong_place = client.post('/api/v1/blogs/me/posts', json=story(place_slug='phewa-lake'), headers=headers)
    assert wrong_place.status_code == 422
    unknown = client.post('/api/v1/blogs/me/posts', json=story(destination_slug='atlantis', place_slug=None), headers=headers)
    assert unknown.status_code == 422


def test_bloggers_cannot_use_each_others_media_or_posts() -> None:
    owner, _, _ = approved_blogger('Owner')
    other, _, _ = approved_blogger('Other')
    photo = upload(owner, JPEG).json()
    post = client.post('/api/v1/blogs/me/posts', json=story(), headers=owner).json()

    stolen = client.post('/api/v1/blogs/me/posts', json=story(media_ids=[photo['id']]), headers=other)
    assert stolen.status_code == 422
    assert client.put(f"/api/v1/blogs/me/posts/{post['id']}", json=story(), headers=other).status_code == 404
    assert client.delete(f"/api/v1/blogs/me/posts/{post['id']}", headers=other).status_code == 404
    assert client.delete(f"/api/v1/blogs/me/media/{photo['id']}", headers=other).status_code == 404


def test_editing_removes_dropped_media_and_delete_cleans_up_files() -> None:
    headers, _, _ = approved_blogger()
    keep = upload(headers, JPEG).json()
    drop = upload(headers, JPEG).json()
    post = client.post('/api/v1/blogs/me/posts', json=story(media_ids=[keep['id'], drop['id']]), headers=headers).json()

    updated = client.put(
        f"/api/v1/blogs/me/posts/{post['id']}",
        json=story(title='Sunrise over the hills, again', media_ids=[keep['id']], publish=False),
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()['title'] == 'Sunrise over the hills, again'
    assert updated.json()['status'] == 'draft'
    assert [item['id'] for item in updated.json()['media']] == [keep['id']]
    assert not media_path(drop['url']).exists()
    assert media_path(keep['url']).exists()

    assert client.delete(f"/api/v1/blogs/me/posts/{post['id']}", headers=headers).status_code == 204
    assert not media_path(keep['url']).exists()
    assert client.get(f"/api/v1/blogs/me/posts/{post['id']}", headers=headers).status_code == 404


def test_admin_can_hide_posts_and_suspension_hides_all_stories() -> None:
    headers, user_id, _ = approved_blogger('Moderated Writer')
    admin = admin_headers()
    post = client.post('/api/v1/blogs/me/posts', json=story(), headers=headers).json()

    hidden = client.patch(f"/api/v1/admin/blogs/posts/{post['id']}/visibility", json={'hidden': True}, headers=admin)
    assert hidden.status_code == 200
    assert hidden.json()['is_hidden'] is True
    assert client.get(f"/api/v1/blogs/posts/{post['slug']}").status_code == 404
    client.patch(f"/api/v1/admin/blogs/posts/{post['id']}/visibility", json={'hidden': False}, headers=admin)
    assert client.get(f"/api/v1/blogs/posts/{post['slug']}").status_code == 200

    client.patch(f'/api/v1/admin/blogs/bloggers/{user_id}', json={'status': 'suspended'}, headers=admin)
    assert client.get(f"/api/v1/blogs/posts/{post['slug']}").status_code == 404
    assert client.get(f'/api/v1/blogs/authors/{user_id}').status_code == 404
    assert client.post('/api/v1/blogs/me/posts', json=story(), headers=headers).status_code == 403

    bloggers = client.get('/api/v1/admin/blogs/bloggers', params={'status': 'suspended'}, headers=admin).json()
    assert user_id in {item['user_id'] for item in bloggers}
    summary = client.get('/api/v1/admin/blogs/summary', headers=admin)
    assert summary.status_code == 200
    assert summary.json()['bloggers_by_status']['suspended'] >= 1


def test_guides_sync_is_repeatable_and_public() -> None:
    db = SessionLocal()
    try:
        sync_guides(db)
        created, updated = sync_guides(db)
    finally:
        db.close()
    assert created == 0
    assert updated == len(GUIDES)

    guides = client.get('/api/v1/blogs', params={'kind': 'guide', 'limit': 60}).json()
    assert guides['total'] == len(GUIDES)
    first = guides['items'][0]
    assert first['author'] is None
    assert first['photo_assets']
    detail = client.get('/api/v1/blogs/posts/guide-bhaktapur').json()
    assert detail['destination_name'] == 'Bhaktapur'
    assert '## The squares' in detail['body']
    search = client.get('/api/v1/blogs', params={'q': 'stupa', 'kind': 'guide'}).json()
    assert {item['slug'] for item in search['items']} >= {'guide-swayambhunath', 'guide-boudhanath'}


def test_test_storytellers_publish_nothing_and_are_development_only(monkeypatch) -> None:
    db = SessionLocal()
    try:
        created = seed_sample_bloggers(db)
        assert len(created) == 4
        assert seed_sample_bloggers(db) == []
        users = db.query(User).filter(User.email.in_(created)).all()
        assert all(user.email.endswith('@example.com') for user in users)
        assert db.query(BlogPost).filter(BlogPost.author_user_id.in_([user.id for user in users])).count() == 0
        monkeypatch.setattr(get_settings(), 'environment', 'production')
        with pytest.raises(RuntimeError):
            seed_sample_bloggers(db)
    finally:
        db.close()

    stories = client.get('/api/v1/blogs', params={'kind': 'story', 'limit': 60}).json()['items']
    assert not [item for item in stories if item['is_sample']]
    admin = client.get('/api/v1/admin/blogs/bloggers', headers=admin_headers()).json()
    rows = [row for row in admin if row['email'] in created]
    assert sorted(row['status'] for row in rows) == ['approved', 'approved', 'pending', 'pending']


def test_bhaktapur_guide_gets_the_clip_once() -> None:
    admin_headers()  # makes sure an admin exists to own the clip
    db = SessionLocal()
    try:
        sync_guides(db)
        attach_guide_video(db)
        assert attach_guide_video(db) is False  # only once
    finally:
        db.close()
    detail = client.get('/api/v1/blogs/posts/guide-bhaktapur-evening').json()
    assert detail['kind'] == 'guide'
    videos = [item for item in detail['media'] if item['kind'] == 'video']
    assert len(videos) == 1
    assert 'CC BY' not in (videos[0]['caption'] or '')
    assert client.get(videos[0]['url'], headers={'Range': 'bytes=0-15'}).status_code == 206


def test_old_placeholder_story_becomes_a_guide_in_place(monkeypatch) -> None:
    _, user_id, _ = approved_blogger('Old Placeholder')
    slug = f'guide-adopted-{uuid4().hex[:8]}'
    monkeypatch.setitem(seeding.FORMER_SAMPLE_GUIDES, 'kathmandu', slug)
    db = SessionLocal()
    try:
        post = BlogPost(
            slug=f'sample-kathmandu-{user_id}',
            kind=BlogPostKind.STORY,
            title='Placeholder',
            body='Placeholder body',
            destination_slug='kathmandu',
            author_user_id=user_id,
            status=BlogPostStatus.PUBLISHED,
            is_hidden=False,
            is_sample=True,
        )
        db.add(post)
        db.commit()
        post_id = post.id
        assert seeding.adopt_former_samples(db) == 1
        db.commit()
        db.expire_all()
        adopted = db.get(BlogPost, post_id)
        assert (adopted.slug, adopted.kind, adopted.author_user_id, adopted.is_sample) == (
            slug, BlogPostKind.GUIDE, None, False,
        )
        assert seeding.adopt_former_samples(db) == 0
    finally:
        db.close()


def test_media_helpers() -> None:
    assert sniff(JPEG[:32]) == (BlogMediaKind.IMAGE, 'jpg')
    assert sniff(MP4[:32]) == (BlogMediaKind.VIDEO, 'mp4')
    assert sniff(b'GIF89a' + b'\x00' * 26) is None
    assert parse_range('bytes=10-19', 100) == (10, 19)
    assert parse_range('bytes=90-', 100) == (90, 99)
    assert parse_range('bytes=-10', 100) == (90, 99)
    assert parse_range('bytes=200-', 100) is None
    assert parse_range('bytes=0-1,5-6', 100) is None


def test_unique_slugs_for_same_title() -> None:
    headers, _, _ = approved_blogger()
    first = client.post('/api/v1/blogs/me/posts', json=story(title=f'Same title {uuid4().hex[:4]}'), headers=headers).json()
    second = client.post('/api/v1/blogs/me/posts', json=story(title=first['title']), headers=headers).json()
    assert first['slug'] != second['slug']


def test_auto_excerpt_keeps_list_items_apart():
    from app.features.blogs.service import make_excerpt

    body = '## Highlights\n- Potters at work\n- The Nyatapola glowing\n\nWe stayed until dusk.'
    assert make_excerpt(body) == 'Potters at work. The Nyatapola glowing. We stayed until dusk.'
