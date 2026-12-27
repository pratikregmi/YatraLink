"""Travelers and local guides can write stories; an admin reviews each one before it goes live."""

from app.adapters.mail.mailer import MemoryMailer
from app.features.blogs.service import MAX_WAITING_PER_AUTHOR
from tests.test_admin_and_guides import admin_headers, client, session
from tests.test_blogs import approved_blogger, story

API = '/api/v1'


def public_slugs() -> set[str]:
    response = client.get(f'{API}/blogs', params={'limit': 60})
    assert response.status_code == 200
    return {item['slug'] for item in response.json()['items']}


def queue_ids(admin) -> list[int]:
    response = client.get(f'{API}/admin/blogs/review', headers=admin)
    assert response.status_code == 200, response.text
    return [item['id'] for item in response.json()]


def review(admin, post_id: int, decision: str, note: str | None = None):
    return client.post(f'{API}/admin/blogs/posts/{post_id}/review', json={'decision': decision, 'note': note}, headers=admin)


def test_traveler_story_waits_for_admin_then_goes_live() -> None:
    headers, email = session('tourist', 'Wandering Traveler')
    created = client.post(f'{API}/blogs/me/posts', json=story(title='Tea houses on the way to Poon Hill'), headers=headers)
    assert created.status_code == 201, created.text
    post = created.json()
    assert post['status'] == 'pending'
    assert post['needs_review'] is True
    assert post['submitted_at'] is not None
    assert post['published_at'] is None
    assert post['author']['writer_type'] == 'traveler'

    # Not public while it waits: not listed, not readable, no author page.
    assert post['slug'] not in public_slugs()
    assert client.get(f"{API}/blogs/posts/{post['slug']}").status_code == 404
    assert client.get(f"{API}/blogs/authors/{post['author']['id']}").status_code == 404

    admin = admin_headers()
    assert post['id'] in queue_ids(admin)
    waiting = next(item for item in client.get(f'{API}/admin/blogs/review', headers=admin).json() if item['id'] == post['id'])
    assert waiting['author_email'] == email
    assert waiting['body'].startswith('We walked up')
    assert waiting['was_published_before'] is False
    assert client.get(f'{API}/admin/blogs/summary', headers=admin).json()['waiting_posts'] >= 1

    MemoryMailer.outbox.clear()
    approved = review(admin, post['id'], 'approve')
    assert approved.status_code == 200, approved.text
    assert approved.json()['status'] == 'published'
    assert [message.recipient for message in MemoryMailer.outbox] == [email]
    assert 'published' in MemoryMailer.outbox[0].subject.lower()

    assert post['slug'] in public_slugs()
    detail = client.get(f"{API}/blogs/posts/{post['slug']}")
    assert detail.status_code == 200
    assert detail.json()['author']['writer_type'] == 'traveler'
    author = client.get(f"{API}/blogs/authors/{post['author']['id']}")
    assert author.status_code == 200
    assert author.json()['writer_type'] == 'traveler'
    assert [item['slug'] for item in author.json()['posts']] == [post['slug']]
    assert post['id'] not in queue_ids(admin)

    # Reviewing twice is refused.
    assert review(admin, post['id'], 'approve').status_code == 409


def test_sending_back_needs_a_note_and_the_writer_sees_it() -> None:
    headers, email = session('guide', 'Valley Guide')
    post = client.post(f'{API}/blogs/me/posts', json=story(title='Morning at Boudha stupa'), headers=headers).json()
    assert post['status'] == 'pending'
    assert post['author']['writer_type'] == 'local_guide'
    admin = admin_headers()

    assert review(admin, post['id'], 'reject').status_code == 422
    assert review(admin, post['id'], 'reject', '   ').status_code == 422
    assert review(admin, post['id'], 'reject', 'x' * 501).status_code == 422

    MemoryMailer.outbox.clear()
    sent_back = review(admin, post['id'], 'reject', 'Please add which trail you took.')
    assert sent_back.status_code == 200, sent_back.text
    assert sent_back.json()['status'] == 'rejected'
    assert [message.recipient for message in MemoryMailer.outbox] == [email]
    assert 'Please add which trail you took.' in MemoryMailer.outbox[0].body

    mine = client.get(f"{API}/blogs/me/posts/{post['id']}", headers=headers).json()
    assert mine['status'] == 'rejected'
    assert mine['review_note'] == 'Please add which trail you took.'
    assert client.get(f"{API}/blogs/posts/{post['slug']}").status_code == 404

    # Fixing and sending again clears the note and puts it back in the queue.
    resent = client.put(f"{API}/blogs/me/posts/{post['id']}", json=story(title='Morning at Boudha stupa'), headers=headers)
    assert resent.status_code == 200, resent.text
    assert resent.json()['status'] == 'pending'
    assert resent.json()['review_note'] is None
    assert post['id'] in queue_ids(admin)


def test_editing_a_live_story_sends_it_back_for_review() -> None:
    headers, _ = session('tourist', 'Editing Traveler')
    post = client.post(f'{API}/blogs/me/posts', json=story(title='Rafting the Trishuli'), headers=headers).json()
    admin = admin_headers()
    assert review(admin, post['id'], 'approve').status_code == 200
    first_published = client.get(f"{API}/blogs/posts/{post['slug']}").json()['published_at']

    edited = client.put(f"{API}/blogs/me/posts/{post['id']}", json=story(title='Rafting the Trishuli', body='Changed text ' * 10), headers=headers)
    assert edited.json()['status'] == 'pending'
    assert client.get(f"{API}/blogs/posts/{post['slug']}").status_code == 404
    waiting = next(item for item in client.get(f'{API}/admin/blogs/review', headers=admin).json() if item['id'] == post['id'])
    assert waiting['was_published_before'] is True

    assert review(admin, post['id'], 'approve').status_code == 200
    assert client.get(f"{API}/blogs/posts/{post['slug']}").json()['published_at'] == first_published


def test_drafts_stay_private_and_out_of_the_queue() -> None:
    headers, _ = session('tourist', 'Drafting Traveler')
    post = client.post(f'{API}/blogs/me/posts', json=story(title='Notes from Bandipur', publish=False), headers=headers).json()
    assert post['status'] == 'draft'
    assert post['id'] not in queue_ids(admin_headers())
    assert [item['id'] for item in client.get(f'{API}/blogs/me/posts', headers=headers).json()] == [post['id']]


def test_waiting_stories_are_capped_per_writer() -> None:
    headers, _ = session('tourist', 'Busy Traveler')
    for index in range(MAX_WAITING_PER_AUTHOR):
        assert client.post(f'{API}/blogs/me/posts', json=story(title=f'Day {index + 1} on the trail'), headers=headers).status_code == 201
    over = client.post(f'{API}/blogs/me/posts', json=story(title='One story too many'), headers=headers)
    assert over.status_code == 429
    # A draft is still fine.
    assert client.post(f'{API}/blogs/me/posts', json=story(title='Saved for later', publish=False), headers=headers).status_code == 201


def test_storytellers_still_publish_directly_and_review_is_admin_only() -> None:
    headers, _, _ = approved_blogger('Direct Storyteller')
    post = client.post(f'{API}/blogs/me/posts', json=story(title='Lakeside evening in Pokhara'), headers=headers).json()
    assert post['status'] == 'published'
    assert post['needs_review'] is False
    assert post['author']['writer_type'] == 'storyteller'
    assert post['id'] not in queue_ids(admin_headers())

    traveler, _ = session('tourist', 'Curious Traveler')
    assert client.get(f'{API}/admin/blogs/review', headers=traveler).status_code == 403
    pending = client.post(f'{API}/blogs/me/posts', json=story(title='Trying to approve myself'), headers=traveler).json()
    assert review(traveler, pending['id'], 'approve').status_code == 403
    # The story can't be reviewed if it isn't waiting.
    assert review(admin_headers(), post['id'], 'approve').status_code == 409
