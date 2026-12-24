from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.core.errors import ApplicationError
from app.adapters.persistence.database import SessionLocal
from app.adapters.security.password_hasher import hash_password
from app.domain.models import AdminAuditLog, Booking, BookingStatus, Provider, ProviderCategory, ProviderStatus, RefreshToken, User, UserRole, VerificationStatus, VerificationType
from app.features.verifications.wiring import build_verification_service
from app.features.reviews.wiring import build_review_service
from app.features.auth.wiring import build_auth_service


class FakeMailer:
    def __init__(self) -> None:
        self.messages: list[dict[str, str]] = []

    def send(self, *, recipient: str, subject: str, body: str, html: str | None = None) -> None:
        self.messages.append({'recipient': recipient, 'subject': subject, 'body': body})


def email(prefix: str) -> str:
    return f'{prefix}-{uuid4().hex[:10]}@example.com'


def make_user(db, prefix: str, role: UserRole) -> User:
    record = User(
        full_name=prefix,
        email=email(prefix.lower().replace(' ', '-')),
        password_hash=hash_password('StrongPass123!'),
        role=role,
        is_active=True,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def make_provider(db, guide: User, status: ProviderStatus = ProviderStatus.APPROVED) -> Provider:
    provider = Provider(
        user_id=guide.id,
        category=ProviderCategory.GUIDE,
        bio='A provider profile with enough description.',
        years_experience=5,
        daily_rate=Decimal('120.00'),
        status=status,
    )
    db.add(provider)
    db.commit()
    db.refresh(provider)
    return provider


def test_verification_review_records_audit_and_computes_trust() -> None:
    db = SessionLocal()
    try:
        guide = make_user(db, 'Verification Guide', UserRole.LOCAL_GUIDE)
        admin = make_user(db, 'Verification Admin', UserRole.ADMIN)
        make_provider(db, guide)
        service = build_verification_service(db)

        records = [
            service.submit(current_user=guide, verification_type=item, value=f'{item.value}-value')
            for item in VerificationType
        ]
        for record in records:
            service.review(
                actor=admin,
                provider_id=record.provider_id,
                verification_id=record.id,
                status=VerificationStatus.APPROVED,
                reason='Checked by administration',
            )

        assert service.trust_level(records[0].provider_id) == 'high'
        assert any(log.action == 'provider.verification_reviewed' for log in db.query(AdminAuditLog).all())
    finally:
        db.close()


def test_rejected_verification_requires_reason() -> None:
    db = SessionLocal()
    try:
        guide = make_user(db, 'Rejected Guide', UserRole.LOCAL_GUIDE)
        admin = make_user(db, 'Rejecting Admin', UserRole.ADMIN)
        provider = make_provider(db, guide)
        record = build_verification_service(db).submit(
            current_user=guide,
            verification_type=VerificationType.PHONE,
            value='+9770000000000',
        )
        with pytest.raises(ApplicationError, match='reason'):
            build_verification_service(db).review(
                actor=admin,
                provider_id=provider.id,
                verification_id=record.id,
                status=VerificationStatus.REJECTED,
                reason=None,
            )
    finally:
        db.close()


def test_email_verification_and_password_reset_are_one_use_and_revoke_sessions() -> None:
    db = SessionLocal()
    try:
        user = make_user(db, 'Token User', UserRole.TOURIST)
        mailer = FakeMailer()
        service = build_auth_service(db, mailer=mailer)
        email_token = service.issue_email_verification(user)
        service.verify_email(email_token)
        with pytest.raises(ApplicationError, match='already verified'):
            service.verify_email(email_token)

        session = service.issue_session(user)
        reset_token = service.issue_password_reset(user.email)
        assert reset_token is not None
        service.reset_password(reset_token, 'NewStrongPass123!', 'NewStrongPass123!')
        with pytest.raises(ApplicationError, match='Invalid or expired'):
            service.reset_password(reset_token, 'AnotherStrongPass123!', 'AnotherStrongPass123!')
        stored_session = db.query(RefreshToken).filter(RefreshToken.user_id == user.id).all()
        assert stored_session
        assert all(item.revoked_at is not None for item in stored_session)
        assert len(mailer.messages) == 2
        assert session.access_token
    finally:
        db.close()


def test_completed_booking_can_be_reviewed_once_and_hidden_from_average() -> None:
    db = SessionLocal()
    try:
        tourist = make_user(db, 'Review Tourist', UserRole.TOURIST)
        guide = make_user(db, 'Review Guide', UserRole.LOCAL_GUIDE)
        provider = make_provider(db, guide)
        booking = Booking(
            tourist_id=tourist.id,
            provider_id=provider.id,
            status=BookingStatus.COMPLETED,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc) + timedelta(days=1),
            price_snapshot=Decimal('120.00'),
        )
        db.add(booking)
        db.commit()
        db.refresh(booking)
        service = build_review_service(db)
        review = service.create(tourist=tourist, provider_id=provider.id, booking_id=booking.id, rating=5, comment='Excellent')

        assert service.list_for_provider(provider.id)[1] == 5.0
        with pytest.raises(ApplicationError, match='already been reviewed'):
            service.create(tourist=tourist, provider_id=provider.id, booking_id=booking.id, rating=4, comment='Duplicate')
        service.hide(review_id=review.id)
        assert service.list_for_provider(provider.id)[1] is None
    finally:
        db.close()
