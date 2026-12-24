from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from app.adapters.persistence.database import SessionLocal
from app.adapters.mail.mailer import MemoryMailer
from app.adapters.security.password_hasher import hash_password
from app.main import app
from app.domain.models import Booking, BookingStatus, User, UserRole

PASSWORD = 'Strong!Pass123'
client = TestClient(app)


def unique_email(prefix: str) -> str:
    return f'{prefix}-{uuid4().hex[:10]}@example.com'


def admin_headers() -> dict[str, str]:
    email = unique_email('admin')
    db = SessionLocal()
    try:
        db.add(
            User(
                full_name='Test Admin',
                email=email,
                password_hash=hash_password(PASSWORD),
                role=UserRole.ADMIN,
                is_active=True,
                email_verified_at=datetime.now(timezone.utc),
            ),
        )
        db.commit()
    finally:
        db.close()
    response = client.post('/api/v1/auth/admin/login', json={'email': email, 'password': PASSWORD})
    assert response.status_code == 200, response.text
    return {'Authorization': f"Bearer {response.json()['access_token']}"}


def session(path: str, name: str, **extra) -> tuple[dict[str, str], str]:
    email = unique_email(path)
    signup = client.post(
        f'/api/v1/auth/{path}/signup',
        json={'full_name': name, 'email': email, 'password': PASSWORD, 'password_confirmation': PASSWORD, 'consent_given': True, **extra},
    )
    assert signup.status_code == 201, signup.text
    login = client.post(f'/api/v1/auth/{path}/login', json={'email': email, 'password': PASSWORD})
    assert login.status_code == 200, login.text
    return {'Authorization': f"Bearer {login.json()['access_token']}"}, email


def onboard(headers: dict[str, str]) -> dict:
    response = client.post(
        '/api/v1/providers/onboard',
        json={
            'category': 'guide',
            'bio': 'I guide visitors through the old squares of Patan.',
            'years_experience': 4,
            'daily_rate': '35.00',
            'languages': ['English', 'Japanese'],
            'destinations': ['patan'],
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_admin_login_is_only_for_administrators() -> None:
    _, email = session('tourist', 'Not An Admin')
    response = client.post('/api/v1/auth/admin/login', json={'email': email, 'password': PASSWORD})
    assert response.status_code == 401
    assert 'tourist' in response.json()['detail']


def test_admin_endpoints_require_admin() -> None:
    headers, _ = session('tourist', 'Curious Tourist')
    for path in ('/api/v1/admin/overview', '/api/v1/admin/providers', '/api/v1/admin/reviews'):
        assert client.get(path, headers=headers).status_code == 403


def test_admin_reviews_guide_application_end_to_end() -> None:
    admin = admin_headers()
    guide, guide_email = session('guide', 'Hana Lama', service_category='guide')

    pending = client.get('/api/v1/admin/providers', params={'status': 'pending'}, headers=admin).json()
    mine = next(item for item in pending if item['email'] == guide_email)
    assert mine['profile_complete'] is False

    too_early = client.patch(f"/api/v1/admin/providers/{mine['id']}/review", json={'status': 'approved'}, headers=admin)
    assert too_early.status_code == 409, too_early.text

    onboard(guide)
    listed = client.get('/api/v1/admin/providers', headers=admin).json()
    mine = next(item for item in listed if item['email'] == guide_email)
    assert mine['profile_complete'] is True
    assert mine['languages'] == ['English', 'Japanese']
    assert mine['destinations'] == ['patan']
    assert mine['trust_level'] == 'unverified'

    submitted = client.post('/api/v1/providers/verifications', json={'verification_type': 'phone', 'value': '+977 980000000'}, headers=guide)
    assert submitted.status_code == 201, submitted.text
    mine = next(item for item in client.get('/api/v1/admin/providers', headers=admin).json() if item['email'] == guide_email)
    assert [record['status'] for record in mine['verifications']] == ['pending']

    MemoryMailer.outbox.clear()
    approved = client.patch(f"/api/v1/admin/providers/{mine['id']}/review", json={'status': 'approved'}, headers=admin)
    assert approved.status_code == 200, approved.text
    assert any(message.recipient == guide_email and 'live' in message.subject for message in MemoryMailer.outbox)

    reviewed = client.patch(
        f"/api/v1/admin/providers/{mine['id']}/verifications/{mine['verifications'][0]['id']}/review",
        json={'status': 'approved'},
        headers=admin,
    )
    assert reviewed.status_code == 200, reviewed.text
    me = client.get('/api/v1/providers/me', headers=guide).json()
    assert me['status'] == 'approved'
    assert me['trust_level'] == 'basic'

    overview = client.get('/api/v1/admin/overview', headers=admin).json()
    assert overview['providers_by_status']['approved'] >= 1
    assert overview['users_by_role']['ADMIN'] >= 1


def test_guide_can_edit_profile_and_rejected_profile_returns_to_review() -> None:
    admin = admin_headers()
    guide, _ = session('guide', 'Edit Guide', service_category='guide')
    profile = onboard(guide)

    client.patch(f"/api/v1/admin/providers/{profile['id']}/review", json={'status': 'rejected'}, headers=admin)
    edited = client.patch(
        '/api/v1/providers/me',
        json={'daily_rate': '42.50', 'languages': ['english', 'Hindi'], 'destinations': ['patan', 'bhaktapur']},
        headers=guide,
    )
    assert edited.status_code == 200, edited.text
    body = edited.json()
    assert body['daily_rate'] == '42.50'
    assert body['languages'] == ['English', 'Hindi']
    assert body['destinations'] == ['patan', 'bhaktapur']
    assert body['status'] == 'pending'

    bad = client.patch('/api/v1/providers/me', json={'languages': ['Elvish']}, headers=guide)
    assert bad.status_code == 422


def test_booking_emails_reach_guide_and_tourist() -> None:
    admin = admin_headers()
    guide, guide_email = session('guide', 'Mail Guide', service_category='guide')
    profile = onboard(guide)
    client.patch(f"/api/v1/admin/providers/{profile['id']}/review", json={'status': 'approved'}, headers=admin)
    tourist, tourist_email = session('tourist', 'Mail Tourist')

    MemoryMailer.outbox.clear()
    start = (datetime.now(timezone.utc) + timedelta(days=20)).date()
    booking = client.post(
        '/api/v1/bookings',
        json={
            'provider_id': profile['id'],
            'start_date': f'{start}T00:00:00Z',
            'end_date': f'{start + timedelta(days=2)}T00:00:00Z',
            'notes': 'Two days around Patan please',
        },
        headers=tourist,
    )
    assert booking.status_code == 201, booking.text
    request_mail = [message for message in MemoryMailer.outbox if message.recipient == guide_email]
    assert request_mail and 'Mail Tourist' in request_mail[0].subject
    assert 'Two days around Patan please' in request_mail[0].body

    guide_view = client.get('/api/v1/bookings', headers=guide).json()
    assert guide_view[0]['tourist_name'] == 'Mail Tourist'

    MemoryMailer.outbox.clear()
    accepted = client.patch(f"/api/v1/bookings/{booking.json()['id']}/status", json={'status': 'accepted'}, headers=guide)
    assert accepted.status_code == 200, accepted.text
    assert any(message.recipient == tourist_email and 'confirmed' in message.subject for message in MemoryMailer.outbox)


def test_admin_can_hide_and_show_reviews() -> None:
    admin = admin_headers()
    guide, _ = session('guide', 'Reviewed Guide', service_category='guide')
    profile = onboard(guide)
    client.patch(f"/api/v1/admin/providers/{profile['id']}/review", json={'status': 'approved'}, headers=admin)
    tourist, tourist_email = session('tourist', 'Review Writer')

    db = SessionLocal()
    try:
        tourist_user = db.query(User).filter(User.email == tourist_email).one()
        start = datetime.now(timezone.utc) - timedelta(days=4)
        record = Booking(
            tourist_id=tourist_user.id,
            provider_id=profile['id'],
            status=BookingStatus.COMPLETED,
            start_date=start,
            end_date=start + timedelta(days=1),
            price_snapshot=35,
        )
        db.add(record)
        db.commit()
        booking_id = record.id
    finally:
        db.close()

    created = client.post(f"/api/v1/providers/{profile['id']}/reviews", json={'booking_id': booking_id, 'rating': 5, 'comment': 'Great day'}, headers=tourist)
    assert created.status_code == 201, created.text
    review_id = created.json()['id']

    listed = client.get('/api/v1/admin/reviews', headers=admin).json()
    mine = next(item for item in listed if item['id'] == review_id)
    assert mine['tourist_name'] == 'Review Writer'
    assert mine['provider_name'] == 'Reviewed Guide'

    assert client.patch(f'/api/v1/admin/reviews/{review_id}/hide', headers=admin).json()['is_hidden'] is True
    assert client.get(f"/api/v1/providers/{profile['id']}/reviews").json()['reviews'] == []
    assert client.patch(f'/api/v1/admin/reviews/{review_id}/show', headers=admin).json()['is_hidden'] is False


def test_guide_can_sign_up_without_choosing_a_service_first() -> None:
    admin = admin_headers()
    guide, email = session('guide', 'No Service Yet')

    listed = next(item for item in client.get('/api/v1/admin/providers', headers=admin).json() if item['email'] == email)
    assert listed['profile_complete'] is False

    response = client.post(
        '/api/v1/providers/onboard',
        json={
            'category': 'porter',
            'bio': 'I carry loads safely on the Annapurna trails.',
            'years_experience': 3,
            'languages': ['Nepali', 'English'],
            'destinations': ['annapurna-region'],
        },
        headers=guide,
    )
    assert response.status_code == 201, response.text
    assert response.json()['category'] == 'porter'
