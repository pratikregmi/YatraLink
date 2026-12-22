import re
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import get_settings
from app.infrastructure.mail import mailer as mailer_module
from app.infrastructure.mail.mailer import MailDeliveryError, MemoryMailer, SmtpMailer
from app.main import app

PASSWORD = 'Strong!Pass123'
client = TestClient(app)


@pytest.fixture(autouse=True)
def require_verification(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, 'email_verification_required', True)
    monkeypatch.setattr(settings, 'email_verification_resend_cooldown_seconds', 60)
    MemoryMailer.outbox.clear()
    yield
    MemoryMailer.outbox.clear()


def unique_email(prefix: str) -> str:
    return f'{prefix}-{uuid4().hex[:10]}@example.com'


def signup(role_path: str, email: str, **extra):
    return client.post(
        f'/api/v1/auth/{role_path}/signup',
        json={
            'full_name': 'Asha Gurung',
            'email': email,
            'password': PASSWORD,
            'password_confirmation': PASSWORD,
            'consent_given': True,
            **extra,
        },
    )


def emails_to(address: str):
    return [message for message in MemoryMailer.outbox if message.recipient == address]


def token_from(message) -> str:
    match = re.search(r'/verify-email\?token=([A-Za-z0-9_\-]+)', message.body)
    assert match, message.body
    return match.group(1)


def login(role_path: str, email: str):
    return client.post(f'/api/v1/auth/{role_path}/login', json={'email': email, 'password': PASSWORD})


def test_tourist_signup_sends_verification_email_and_blocks_login_until_verified() -> None:
    email = unique_email('verify-tourist')
    response = signup('tourist', email)
    assert response.status_code == 201
    assert response.json()['email_verified_at'] is None

    sent = emails_to(email)
    assert len(sent) == 1
    assert 'start planning' in sent[0].subject
    assert 'http://frontend.local/verify-email?token=' in sent[0].body
    assert sent[0].html and 'http://frontend.local/verify-email?token=' in sent[0].html

    blocked = login('tourist', email)
    assert blocked.status_code == 403
    assert blocked.json()['detail'] == 'Email verification required'

    verified = client.post('/api/v1/auth/verify-email', json={'token': token_from(sent[0])})
    assert verified.status_code == 200
    assert verified.json() == {
        'detail': 'Email verified successfully',
        'email': email,
        'role': 'TOURIST',
        'full_name': 'Asha Gurung',
    }

    allowed = login('tourist', email)
    assert allowed.status_code == 200
    me = client.get('/api/v1/auth/me', headers={'Authorization': f"Bearer {allowed.json()['access_token']}"})
    assert me.status_code == 200
    assert me.json()['email_verified_at'] is not None


def test_reusing_a_verification_link_reports_already_verified() -> None:
    email = unique_email('verify-twice')
    signup('tourist', email)
    token = token_from(emails_to(email)[0])
    assert client.post('/api/v1/auth/verify-email', json={'token': token}).status_code == 200

    again = client.post('/api/v1/auth/verify-email', json={'token': token})
    assert again.status_code == 409
    assert 'already verified' in again.json()['detail']


def test_unknown_verification_token_is_rejected() -> None:
    response = client.post('/api/v1/auth/verify-email', json={'token': 'not-a-real-token-value'})
    assert response.status_code == 400


def test_local_guide_gets_guide_email_and_role_specific_login_message() -> None:
    email = unique_email('verify-guide')
    assert signup('guide', email, service_category='trekking_guide').status_code == 201
    sent = emails_to(email)
    assert len(sent) == 1
    assert 'guide account' in sent[0].subject
    assert 'reviewed before they appear' in sent[0].body

    verified = client.post('/api/v1/auth/verify-email', json={'token': token_from(sent[0])})
    assert verified.json()['role'] == 'LOCAL_GUIDE'

    wrong_door = login('tourist', email)
    assert wrong_door.status_code == 401
    assert 'local guide account' in wrong_door.json()['detail']
    assert login('guide', email).status_code == 200


def test_resend_respects_cooldown_and_invalidates_old_link(monkeypatch) -> None:
    email = unique_email('verify-resend')
    signup('tourist', email)
    first_token = token_from(emails_to(email)[0])

    response = client.post('/api/v1/auth/verify-email/resend', json={'email': email})
    assert response.status_code == 202
    assert len(emails_to(email)) == 1  # still inside the cooldown window

    monkeypatch.setattr(get_settings(), 'email_verification_resend_cooldown_seconds', 0)
    client.post('/api/v1/auth/verify-email/resend', json={'email': email})
    sent = emails_to(email)
    assert len(sent) == 2

    assert client.post('/api/v1/auth/verify-email', json={'token': first_token}).status_code == 400
    assert client.post('/api/v1/auth/verify-email', json={'token': token_from(sent[1])}).status_code == 200


def test_resend_is_silent_for_unknown_and_verified_accounts(monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), 'email_verification_resend_cooldown_seconds', 0)
    unknown = client.post('/api/v1/auth/verify-email/resend', json={'email': unique_email('nobody')})
    assert unknown.status_code == 202

    email = unique_email('verify-done')
    signup('tourist', email)
    client.post('/api/v1/auth/verify-email', json={'token': token_from(emails_to(email)[0])})
    done = client.post('/api/v1/auth/verify-email/resend', json={'email': email})
    assert done.status_code == 202
    assert done.json() == unknown.json()
    assert len(emails_to(email)) == 1


def test_signup_still_succeeds_when_email_delivery_fails(monkeypatch) -> None:
    class BrokenMailer:
        def send(self, **_kwargs) -> None:
            raise MailDeliveryError('smtp down')

    monkeypatch.setattr('app.application.services.auth_service.get_mailer', lambda _settings=None: BrokenMailer())
    response = signup('tourist', unique_email('verify-broken-mail'))
    assert response.status_code == 201


def test_smtp_mailer_sends_text_and_html_with_starttls_and_login(monkeypatch) -> None:
    calls: dict[str, object] = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            calls['connect'] = (host, port, timeout)

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def starttls(self, context):
            calls['starttls'] = True

        def login(self, username, password):
            calls['login'] = (username, password)

        def send_message(self, message):
            calls['message'] = message

    monkeypatch.setattr(mailer_module.smtplib, 'SMTP', FakeSMTP)
    settings = get_settings().model_copy(update={
        'mail_backend': 'smtp',
        'smtp_host': 'smtp.example.com',
        'smtp_port': 587,
        'smtp_username': 'mailer@example.com',
        'smtp_password': SecretStr('app-password'),
        'mail_from_email': 'hello@example.com',
    })
    SmtpMailer(settings).send(recipient='traveler@example.com', subject='Hi', body='Plain body', html='<p>HTML body</p>')

    assert calls['connect'] == ('smtp.example.com', 587, settings.smtp_timeout_seconds)
    assert calls['starttls'] is True
    assert calls['login'] == ('mailer@example.com', 'app-password')
    message = calls['message']
    assert message['To'] == 'traveler@example.com'
    assert 'hello@example.com' in message['From']
    parts = {part.get_content_type(): part.get_content() for part in message.iter_parts()}
    assert parts['text/plain'].strip() == 'Plain body'
    assert '<p>HTML body</p>' in parts['text/html']
