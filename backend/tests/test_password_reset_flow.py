"""Forgot password, end to end through the API: the email carries a link to the reset page."""
import re

from app.adapters.mail.mailer import MemoryMailer
from tests.test_admin_and_guides import admin_headers, client, session

NEW_PASSWORD = 'Fresh!Start2027'


def reset_mail(email: str):
    return [message for message in MemoryMailer.outbox if message.recipient == email and 'Reset' in message.subject]


def test_reset_email_links_to_the_reset_page_and_the_new_password_works() -> None:
    _, email = session('tourist', 'Forgetful Traveler')
    MemoryMailer.outbox.clear()
    response = client.post('/api/v1/auth/password-reset/request', json={'email': email})
    assert response.status_code == 200
    [mail] = reset_mail(email)
    match = re.search(r'/reset-password\?token=([A-Za-z0-9_-]+)', mail.body)
    assert match, mail.body
    assert mail.html and '/reset-password?token=' in mail.html
    assert 'Hi Forgetful' in mail.body
    token = match.group(1)

    done = client.post('/api/v1/auth/password-reset/confirm', json={'token': token, 'password': NEW_PASSWORD, 'password_confirmation': NEW_PASSWORD})
    assert done.status_code == 200, done.text
    assert client.post('/api/v1/auth/tourist/login', json={'email': email, 'password': NEW_PASSWORD}).status_code == 200
    # One use only.
    again = client.post('/api/v1/auth/password-reset/confirm', json={'token': token, 'password': NEW_PASSWORD, 'password_confirmation': NEW_PASSWORD})
    assert again.status_code == 400 and 'expired' in again.json()['detail']


def test_unknown_and_suspended_accounts_get_the_same_answer_and_no_email() -> None:
    MemoryMailer.outbox.clear()
    unknown = client.post('/api/v1/auth/password-reset/request', json={'email': 'nobody-here@example.org'})
    assert unknown.status_code == 200

    headers, email = session('tourist', 'Suspended Traveler')
    me = client.get('/api/v1/auth/me', headers=headers).json()
    assert client.patch(f"/api/v1/admin/users/{me['id']}/status", json={'is_active': False}, headers=admin_headers()).status_code == 200
    suspended = client.post('/api/v1/auth/password-reset/request', json={'email': email})
    assert suspended.status_code == 200 and suspended.json() == unknown.json()
    assert reset_mail(email) == [] and reset_mail('nobody-here@example.org') == []
