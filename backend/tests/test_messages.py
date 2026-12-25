from datetime import timedelta

from app.adapters.mail.mailer import MemoryMailer
from app.adapters.persistence.database import SessionLocal
from app.core.clock import utc_now
from app.domain.models import AdminAuditLog, ConversationMessage
from app.features.messages.service import MESSAGE_BURST, clean_message
from tests.test_admin_and_guides import admin_headers, client, onboard, session

API = '/api/v1/messages'


def approved_guide(name: str = 'Mina Tamang') -> tuple[dict, dict, str]:
    headers, email = session('guide', name)
    provider = onboard(headers)
    response = client.patch(f"/api/v1/admin/providers/{provider['id']}/review", json={'status': 'approved'}, headers=admin_headers())
    assert response.status_code == 200, response.text
    return headers, provider, email


def mail_to(email: str) -> list:
    return [message for message in MemoryMailer.outbox if message.recipient == email and 'message' in message.subject.lower()]


def start(headers, provider_id: int, body: str = 'Namaste! Are you free in March for Patan?'):
    return client.post(f'{API}/conversations', json={'provider_id': provider_id, 'body': body}, headers=headers)


def test_traveler_and_guide_can_talk_and_nobody_else_can_read() -> None:
    guide_headers, provider, guide_email = approved_guide()
    tourist_headers, tourist_email = session('tourist', 'Anna Traveler')

    started = start(tourist_headers, provider['id'])
    assert started.status_code == 201, started.text
    thread = started.json()
    assert thread['other'] == {'name': 'Mina Tamang', 'role': 'provider', 'provider_id': provider['id'], 'category': 'guide'}
    assert [m['mine'] for m in thread['messages']] == [True]
    assert thread['can_send'] is True
    assert len(mail_to(guide_email)) == 1
    assert f"/messages/{thread['id']}" in mail_to(guide_email)[0].body

    # Starting again reuses the same thread.
    again = start(tourist_headers, provider['id'], 'One more question about prices.')
    assert again.json()['id'] == thread['id']
    assert len(again.json()['messages']) == 2
    # A follow-up from the same sender within 30 minutes sends no second email.
    assert len(mail_to(guide_email)) == 1

    assert client.get(f'{API}/unread-count', headers=guide_headers).json() == {'unread': 2}
    inbox = client.get(f'{API}/conversations', headers=guide_headers).json()
    assert len(inbox) == 1
    assert inbox[0]['other'] == {'name': 'Anna Traveler', 'role': 'traveler', 'provider_id': None, 'category': None}
    assert inbox[0]['unread'] == 2
    assert inbox[0]['last_message'] == 'One more question about prices.'

    opened = client.get(f"{API}/conversations/{thread['id']}", headers=guide_headers)
    assert opened.status_code == 200
    assert [m['mine'] for m in opened.json()['messages']] == [False, False]
    assert client.get(f'{API}/unread-count', headers=guide_headers).json() == {'unread': 0}

    reply = client.post(f"{API}/conversations/{thread['id']}/messages", json={'body': '  Yes, I am free.\n\n\n\nSee you!  '}, headers=guide_headers)
    assert reply.status_code == 201, reply.text
    assert reply.json()['messages'][-1]['body'] == 'Yes, I am free.\n\nSee you!'
    assert len(mail_to(tourist_email)) == 1
    assert client.get(f'{API}/unread-count', headers=tourist_headers).json() == {'unread': 1}

    stranger_headers, _ = session('tourist', 'Nosy Person')
    assert client.get(f"{API}/conversations/{thread['id']}", headers=stranger_headers).status_code == 404
    assert client.post(f"{API}/conversations/{thread['id']}/messages", json={'body': 'hi'}, headers=stranger_headers).status_code == 404
    assert client.get(f'{API}/conversations', headers=stranger_headers).json() == []
    assert client.get(f'{API}/conversations').status_code == 401


def test_only_travelers_start_and_only_with_approved_guides() -> None:
    _, pending, _ = (lambda h: (h[0], onboard(h[0]), h[1]))(session('guide', 'Pending Guide'))
    tourist_headers, _ = session('tourist', 'Keen Traveler')
    assert start(tourist_headers, pending['id']).status_code == 404
    assert start(tourist_headers, 999999).status_code == 404

    guide_headers, provider, _ = approved_guide('Other Guide')
    other_guide_headers, _, _ = approved_guide('Third Guide')
    assert start(other_guide_headers, provider['id']).status_code == 403
    assert start(tourist_headers, provider['id'], '   ').status_code == 422
    assert start(tourist_headers, provider['id'], 'x' * 2001).status_code == 422


def test_suspended_guide_closes_the_thread() -> None:
    _, provider, _ = approved_guide('Soon Paused')
    tourist_headers, _ = session('tourist', 'Patient Traveler')
    thread = start(tourist_headers, provider['id']).json()
    paused = client.patch(f"/api/v1/admin/providers/{provider['id']}/review", json={'status': 'suspended'}, headers=admin_headers())
    assert paused.status_code == 200, paused.text

    view = client.get(f"{API}/conversations/{thread['id']}", headers=tourist_headers).json()
    assert view['can_send'] is False
    assert view['closed_reason']
    assert client.post(f"{API}/conversations/{thread['id']}/messages", json={'body': 'Hello?'}, headers=tourist_headers).status_code == 409


def test_senders_are_rate_limited() -> None:
    _, provider, _ = approved_guide('Busy Guide')
    tourist_headers, _ = session('tourist', 'Chatty Traveler')
    for index in range(MESSAGE_BURST):
        assert start(tourist_headers, provider['id'], f'message {index}').status_code == 201
    assert start(tourist_headers, provider['id'], 'one too many').status_code == 429


def test_recipient_reports_and_admin_removes_or_dismisses() -> None:
    guide_headers, provider, _ = approved_guide('Reported Guide')
    tourist_headers, _ = session('tourist', 'Careful Traveler')
    thread = start(tourist_headers, provider['id'], 'Hello there').json()
    sent = client.post(f"{API}/conversations/{thread['id']}/messages", json={'body': 'Pay me outside the site please'}, headers=guide_headers)
    bad_id = sent.json()['messages'][-1]['id']
    good = client.post(f"{API}/conversations/{thread['id']}/messages", json={'body': 'Meet at Patan Durbar Square'}, headers=guide_headers)
    good_id = good.json()['messages'][-1]['id']

    # Senders and strangers can't report.
    assert client.post(f'{API}/{bad_id}/report', headers=guide_headers).status_code == 422
    stranger, _ = session('tourist', 'Stranger')
    assert client.post(f'{API}/{bad_id}/report', headers=stranger).status_code == 404

    assert client.post(f'{API}/{bad_id}/report', headers=tourist_headers).status_code == 204
    assert client.post(f'{API}/{bad_id}/report', headers=tourist_headers).status_code == 204
    assert client.post(f'{API}/{good_id}/report', headers=tourist_headers).status_code == 204
    view = client.get(f"{API}/conversations/{thread['id']}", headers=tourist_headers).json()
    assert [m['reported'] for m in view['messages']] == [False, True, True]
    # The guide isn't told who reported what.
    guide_view = client.get(f"{API}/conversations/{thread['id']}", headers=guide_headers).json()
    assert not any(m['reported'] for m in guide_view['messages'])

    assert client.get('/api/v1/admin/messages/reported', headers=tourist_headers).status_code == 403
    admin = admin_headers()
    reported = {item['id']: item for item in client.get('/api/v1/admin/messages/reported', headers=admin).json()}
    assert {bad_id, good_id} <= set(reported)
    assert reported[bad_id]['body'] == 'Pay me outside the site please'
    assert reported[bad_id]['reported_by_name'] == 'Careful Traveler'
    assert reported[bad_id]['sender_name'] == 'Reported Guide'

    removed = client.post(f'/api/v1/admin/messages/{bad_id}/remove', headers=admin)
    assert removed.status_code == 200, removed.text
    assert removed.json()['removed'] is True and removed.json()['body'] is None
    dismissed = client.post(f'/api/v1/admin/messages/{good_id}/dismiss', headers=admin)
    assert dismissed.status_code == 200
    # Unreported messages can't be acted on.
    assert client.post(f"/api/v1/admin/messages/{thread['messages'][0]['id']}/remove", headers=admin).status_code == 404

    remaining = {item['id'] for item in client.get('/api/v1/admin/messages/reported', headers=admin).json()}
    assert bad_id not in remaining and good_id not in remaining

    view = client.get(f"{API}/conversations/{thread['id']}", headers=tourist_headers).json()
    assert view['messages'][1] == {**view['messages'][1], 'body': None, 'removed': True}
    assert view['messages'][2]['reported'] is False
    inbox = client.get(f'{API}/conversations', headers=guide_headers).json()
    assert inbox[0]['last_message'] == 'Meet at Patan Durbar Square'

    db = SessionLocal()
    try:
        assert db.get(ConversationMessage, bad_id).body == ''
        actions = {row.action for row in db.query(AdminAuditLog).filter(AdminAuditLog.action.like('message.%'))}
        assert {'message.removed', 'message.report_dismissed'} <= actions
    finally:
        db.close()


def test_quiet_time_sends_a_new_email() -> None:
    _, provider, guide_email = approved_guide('Email Guide')
    tourist_headers, _ = session('tourist', 'Returning Traveler')
    thread = start(tourist_headers, provider['id'], 'First').json()
    db = SessionLocal()
    try:
        message = db.get(ConversationMessage, thread['messages'][0]['id'])
        message.created_at = utc_now() - timedelta(hours=2)
        db.commit()
    finally:
        db.close()
    start(tourist_headers, provider['id'], 'Back again')
    assert len(mail_to(guide_email)) == 2


def test_clean_message_trims_and_collapses_blank_lines() -> None:
    assert clean_message('  hi \r\n\r\n\r\n there  ') == 'hi\n\n there'
    assert clean_message('') == ''
