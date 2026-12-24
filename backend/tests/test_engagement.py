from app.domain.models import StoryComment
from app.adapters.persistence.database import SessionLocal
from tests.test_admin_and_guides import admin_headers, client, session
from tests.test_blogs import approved_blogger, story

API = '/api/v1/blogs'


def published_story(name: str = 'Story Owner') -> tuple[dict, dict]:
    headers, _, _ = approved_blogger(name)
    post = client.post(f'{API}/me/posts', json=story(), headers=headers)
    assert post.status_code == 201, post.text
    return headers, post.json()


def engagement(slug: str, headers: dict | None = None) -> dict:
    response = client.get(f'{API}/posts/{slug}/engagement', headers=headers or {})
    assert response.status_code == 200, response.text
    return response.json()


def comment(slug: str, headers: dict, body: str, parent_id: int | None = None):
    return client.post(f'{API}/posts/{slug}/comments', json={'body': body, 'parent_id': parent_id}, headers=headers)


def test_guests_can_read_but_not_like_or_comment() -> None:
    _, post = published_story()
    assert engagement(post['slug']) == {'like_count': 0, 'liked_by_me': False, 'comment_count': 0, 'comments': []}
    assert client.put(f"{API}/posts/{post['slug']}/like").status_code == 401
    assert client.post(f"{API}/posts/{post['slug']}/comments", json={'body': 'Hi'}).status_code == 401
    assert client.get(f'{API}/posts/no-such-story/engagement').status_code == 404


def test_likes_are_one_per_reader_and_not_for_your_own_story() -> None:
    author, post = published_story()
    slug = post['slug']
    reader, _ = session('tourist', 'Emma Stone')
    other, _ = session('tourist', 'Raj Kumar')

    first = client.put(f'{API}/posts/{slug}/like', headers=reader)
    assert first.status_code == 200 and first.json()['like_count'] == 1 and first.json()['liked_by_me'] is True
    again = client.put(f'{API}/posts/{slug}/like', headers=reader).json()
    assert again['like_count'] == 1  # liking twice does not count twice
    client.put(f'{API}/posts/{slug}/like', headers=other)
    assert engagement(slug)['like_count'] == 2
    assert engagement(slug)['liked_by_me'] is False
    assert engagement(slug, other)['liked_by_me'] is True

    assert client.put(f'{API}/posts/{slug}/like', headers=author).status_code == 403
    removed = client.delete(f'{API}/posts/{slug}/like', headers=reader).json()
    assert removed['like_count'] == 1 and removed['liked_by_me'] is False
    assert client.delete(f'{API}/posts/{slug}/like', headers=reader).json()['like_count'] == 1


def test_comments_and_replies() -> None:
    author, post = published_story('Asha Gurung')
    slug = post['slug']
    reader, _ = session('tourist', 'Emma Stone')

    created = comment(slug, reader, '  Lovely sunrise!\n\n\n\nWhich month was this?  ')
    assert created.status_code == 201, created.text
    data = created.json()
    assert data['comment_count'] == 1
    top = data['comments'][0]
    assert top['body'] == 'Lovely sunrise!\n\nWhich month was this?'
    assert top['author'] == {'name': 'Emma S.', 'label': None}  # readers show first name and initial
    assert top['can_remove'] is True

    reply = comment(slug, author, 'Late October, clear skies.', top['id']).json()
    replies = reply['comments'][0]['replies']
    assert replies[0]['author'] == {'name': 'Asha Gurung', 'label': 'Story author'}

    # A reply to a reply joins the same thread.
    nested = comment(slug, reader, 'Thank you!', replies[0]['id']).json()
    assert len(nested['comments']) == 1 and len(nested['comments'][0]['replies']) == 2
    assert nested['comment_count'] == 3

    admin_reply = comment(slug, admin_headers(), 'Welcome to YatraOne stories.').json()
    assert admin_reply['comments'][-1]['author']['label'] == 'YatraOne team'

    guest_view = engagement(slug)
    assert all(item['can_remove'] is False for item in guest_view['comments'])


def test_comment_validation() -> None:
    _, post = published_story()
    _, other_post = published_story('Other Owner')
    reader, _ = session('tourist', 'Careful Reader')
    slug = post['slug']

    assert comment(slug, reader, '   \n  ').status_code == 422
    assert comment(slug, reader, 'x' * 1001).status_code == 422
    elsewhere = comment(other_post['slug'], reader, 'On another story').json()['comments'][0]['id']
    assert comment(slug, reader, 'Wrong thread', elsewhere).status_code == 422
    assert comment(slug, reader, 'No parent', 999999).status_code == 422


def test_removing_comments() -> None:
    author, post = published_story()
    slug = post['slug']
    reader, _ = session('tourist', 'First Reader')
    stranger, _ = session('tourist', 'Second Reader')

    top = comment(slug, reader, 'Great trip').json()['comments'][0]['id']
    comment(slug, stranger, 'Agreed', top)
    lone = comment(slug, stranger, 'Spam link here').json()['comments'][-1]['id']

    assert client.delete(f'{API}/comments/{top}', headers=stranger).status_code == 403
    assert client.delete(f'{API}/comments/{top}', headers=reader).status_code == 204
    view = engagement(slug)
    # The removed comment stays as a placeholder because a reply is still under it.
    assert view['comments'][0] == {**view['comments'][0], 'removed': True, 'body': None, 'author': None}
    assert len(view['comments'][0]['replies']) == 1
    assert view['comment_count'] == 2
    assert comment(slug, stranger, 'Reply to removed', top).status_code == 422

    # The story's author can tidy their own comments section.
    assert client.delete(f'{API}/comments/{lone}', headers=author).status_code == 204
    assert [item['id'] for item in engagement(slug)['comments']] == [top]
    assert client.delete(f'{API}/comments/{lone}', headers=author).status_code == 404

    reply_id = engagement(slug)['comments'][0]['replies'][0]['id']
    assert client.delete(f'{API}/comments/{reply_id}', headers=admin_headers()).status_code == 204
    assert engagement(slug) == {**engagement(slug), 'comments': [], 'comment_count': 0}

    db = SessionLocal()
    try:
        stored = db.get(StoryComment, lone)
        assert stored.body == '' and stored.removed_at is not None
    finally:
        db.close()


def test_hidden_stories_take_their_engagement_with_them() -> None:
    _, post = published_story()
    reader, _ = session('tourist', 'Hidden Reader')
    comment(post['slug'], reader, 'Before it was hidden')
    client.patch(f"/api/v1/admin/blogs/posts/{post['id']}/visibility", json={'hidden': True}, headers=admin_headers())
    assert client.get(f"{API}/posts/{post['slug']}/engagement").status_code == 404
    assert client.put(f"{API}/posts/{post['slug']}/like", headers=reader).status_code == 404
    assert comment(post['slug'], reader, 'After').status_code == 404


def test_comment_burst_limit() -> None:
    _, post = published_story()
    reader, _ = session('tourist', 'Quick Typer')
    for number in range(8):
        assert comment(post['slug'], reader, f'Comment {number}').status_code == 201
    blocked = comment(post['slug'], reader, 'One too many')
    assert blocked.status_code == 429
