from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.errors import ApplicationError
from app.adapters.security.jwt_service import create_access_token
from app.main import app
from app.adapters.persistence.database import SessionLocal
from app.adapters.security.password_hasher import hash_password
from app.domain.models import ProviderCategory, ProviderStatus, User, UserRole
from app.features.providers.wiring import build_provider_service
from app.features.admin.wiring import build_admin_service


def unique_email(prefix: str) -> str:
    return f'{prefix}-{uuid4().hex[:10]}@example.com'


def make_admin(db) -> User:
    admin = User(
        full_name='Service Test Admin',
        email=unique_email('service-admin'),
        password_hash=hash_password('StrongAdminPass123!'),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def test_admin_service_creates_user_and_audit_log_atomically() -> None:
    db = SessionLocal()
    try:
        admin = make_admin(db)
        service = build_admin_service(db)

        user = service.create_user(
            actor=admin,
            full_name='Created Tourist',
            email=unique_email('created-tourist'),
            password='StrongPass123!',
            password_confirmation='StrongPass123!',
            role=UserRole.TOURIST,
            consent_given=True,
            service_category=None,
        )

        assert user.id is not None
        assert user.created_by_user_id == admin.id
        logs = service.list_audit_logs()
        assert any(log['action'] == 'user.created' and log['target_user_id'] == user.id for log in logs)
    finally:
        db.close()


def test_admin_service_persists_status_and_role_changes() -> None:
    db = SessionLocal()
    try:
        admin = make_admin(db)
        target = User(
            full_name='Role Change Target',
            email=unique_email('role-target'),
            password_hash=hash_password('StrongPass123!'),
            role=UserRole.TOURIST,
            is_active=True,
        )
        db.add(target)
        db.commit()
        db.refresh(target)

        service = build_admin_service(db)
        service.update_status(actor=admin, user_id=target.id, is_active=False)
        service.update_role(actor=admin, user_id=target.id, role=UserRole.LOCAL_GUIDE)

        db.expire_all()
        reloaded = db.get(User, target.id)
        assert reloaded is not None
        assert reloaded.is_active is False
        assert reloaded.role == UserRole.LOCAL_GUIDE
    finally:
        db.close()


def test_provider_service_onboards_and_reviews_provider() -> None:
    db = SessionLocal()
    try:
        admin = make_admin(db)
        guide = User(
            full_name='Service Test Guide',
            email=unique_email('service-guide'),
            password_hash=hash_password('StrongPass123!'),
            role=UserRole.LOCAL_GUIDE,
            is_active=True,
        )
        db.add(guide)
        db.commit()
        db.refresh(guide)

        service = build_provider_service(db)
        provider = service.onboard(
            current_user=guide,
            category=ProviderCategory.TREKKING_GUIDE,
            bio='Experienced mountain guide',
            years_experience=5,
            daily_rate=100,
        )
        reviewed = service.review(actor=admin, provider_id=provider.id, review_status=ProviderStatus.APPROVED)

        assert reviewed.status == ProviderStatus.APPROVED
        assert service.get_by_user_id(guide.id).id == provider.id
    finally:
        db.close()


def test_admin_service_rejects_weak_password() -> None:
    db = SessionLocal()
    try:
        admin = make_admin(db)
        with pytest.raises(ApplicationError) as error:
            build_admin_service(db).create_user(
                actor=admin,
                full_name='Weak Password',
                email=unique_email('weak-password'),
                password='weakpass',
                password_confirmation='weakpass',
                role=UserRole.TOURIST,
                consent_given=True,
                service_category=None,
            )
        assert error.value.status_code == 400
    finally:
        db.close()


@pytest.mark.parametrize(
    'password',
    ['Short1!', 'nouppercase1!', 'NoNumbers!!', 'NoSpecial123'],
)
def test_admin_create_user_endpoint_enforces_password_policy(password: str) -> None:
    db = SessionLocal()
    try:
        admin = make_admin(db)
        token = create_access_token(str(admin.id))
    finally:
        db.close()

    response = TestClient(app).post(
        '/api/v1/admin/users',
        headers={'Authorization': f'Bearer {token}'},
        json={
            'full_name': 'Weak Password',
            'email': unique_email('weak-endpoint'),
            'password': password,
            'password_confirmation': password,
            'role': 'TOURIST',
        },
    )
    assert response.status_code == 422


def test_password_reset_confirm_enforces_password_policy() -> None:
    response = TestClient(app).post(
        '/api/v1/auth/password-reset/confirm',
        json={'token': 'irrelevant', 'password': 'weakpass', 'password_confirmation': 'weakpass'},
    )
    assert response.status_code == 422
