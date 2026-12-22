from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import Boolean, Column, Date, DateTime, Enum as SqlEnum, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.database import Base


class UserRole(str, Enum):
    TOURIST = 'TOURIST'
    LOCAL_GUIDE = 'LOCAL_GUIDE'
    PROVIDER = 'PROVIDER'
    ADMIN = 'ADMIN'


class ProviderCategory(str, Enum):
    GUIDE = 'guide'
    SHERPA = 'sherpa'
    TREKKING_GUIDE = 'trekking_guide'
    PORTER = 'porter'
    DRIVER = 'driver'


class ProviderStatus(str, Enum):
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    SUSPENDED = 'suspended'


class BookingStatus(str, Enum):
    REQUESTED = 'requested'
    ACCEPTED = 'accepted'
    DECLINED = 'declined'
    CANCELLED = 'cancelled'
    COMPLETED = 'completed'


class VerificationType(str, Enum):
    ID = 'id'
    CERTIFICATE = 'certificate'
    EXPERIENCE = 'experience'
    PHONE = 'phone'


class VerificationStatus(str, Enum):
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'


class HealthCheck(Base):
    __tablename__ = 'health_checks'

    id = Column(Integer, primary_key=True, index=True)


class RefreshToken(Base):
    __tablename__ = 'refresh_tokens'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    token_hash = Column(String(255), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    replaced_by_token_hash = Column(String(255), nullable=True, index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = relationship('User', back_populates='refresh_tokens')


class AdminAuditLog(Base):
    __tablename__ = 'admin_audit_logs'

    id = Column(Integer, primary_key=True, index=True)
    actor_user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    action = Column(String(100), nullable=False)
    target_user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    details = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )

    actor = relationship('User', foreign_keys=[actor_user_id])
    target = relationship('User', foreign_keys=[target_user_id])


class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(
        SqlEnum(UserRole, native_enum=False, length=20),
        nullable=False,
        default=UserRole.TOURIST,
    )
    is_active = Column(Boolean, nullable=False, default=True)
    consent_at = Column(DateTime(timezone=True), nullable=True)
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    created_by_user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    refresh_tokens = relationship('RefreshToken', back_populates='user', cascade='all, delete-orphan')
    provider_profile = relationship('Provider', back_populates='user', uselist=False, cascade='all, delete-orphan')
    created_users = relationship('User', back_populates='created_by', foreign_keys=[created_by_user_id])
    created_by = relationship('User', back_populates='created_users', remote_side=[id], foreign_keys=[created_by_user_id])


class Provider(Base):
    __tablename__ = 'providers'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True, index=True)
    category = Column(
        SqlEnum(
            ProviderCategory,
            native_enum=False,
            length=20,
            values_callable=lambda enum_class: [item.value for item in enum_class],
        ),
        nullable=False,
    )
    bio = Column(Text, nullable=False)
    years_experience = Column(Integer, nullable=False)
    daily_rate = Column(Numeric(10, 2), nullable=True)
    languages = Column(String(500), nullable=False, default='')
    region = Column(String(120), nullable=True, index=True)
    status = Column(
        SqlEnum(
            ProviderStatus,
            native_enum=False,
            length=20,
            values_callable=lambda enum_class: [item.value for item in enum_class],
        ),
        nullable=False,
        default=ProviderStatus.PENDING,
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )

    user = relationship('User', back_populates='provider_profile')
    service_areas = relationship(
        'ProviderServiceArea',
        back_populates='provider',
        cascade='all, delete-orphan',
        order_by='ProviderServiceArea.id',
    )

    @property
    def full_name(self) -> str:
        return self.user.full_name if self.user is not None else ''

    @property
    def destinations(self) -> list[str]:
        return [area.destination_slug for area in self.service_areas]


class ProviderServiceArea(Base):
    """A catalog destination (see app.features.explore.catalog) that a provider covers."""

    __tablename__ = 'provider_service_areas'
    __table_args__ = (UniqueConstraint('provider_id', 'destination_slug', name='uq_provider_service_area'),)

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey('providers.id', ondelete='CASCADE'), nullable=False, index=True)
    destination_slug = Column(String(80), nullable=False, index=True)

    provider = relationship('Provider', back_populates='service_areas')


class Booking(Base):
    __tablename__ = 'bookings'

    id = Column(Integer, primary_key=True, index=True)
    tourist_id = Column(Integer, ForeignKey('users.id', ondelete='RESTRICT'), nullable=False, index=True)
    provider_id = Column(Integer, ForeignKey('providers.id', ondelete='RESTRICT'), nullable=False, index=True)
    status = Column(
        SqlEnum(
            BookingStatus,
            native_enum=False,
            length=20,
            values_callable=lambda enum_class: [item.value for item in enum_class],
        ),
        nullable=False,
        default=BookingStatus.REQUESTED,
        index=True,
    )
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    price_snapshot = Column(Numeric(10, 2), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    tourist = relationship('User', foreign_keys=[tourist_id])
    provider = relationship('Provider', foreign_keys=[provider_id])
    review = relationship('Review', uselist=False, viewonly=True)

    @property
    def tourist_name(self) -> str:
        return self.tourist.full_name if self.tourist is not None else ''

    @property
    def provider_name(self) -> str:
        return self.provider.full_name if self.provider is not None else ''

    @property
    def provider_category(self) -> str | None:
        return self.provider.category.value if self.provider is not None else None

    @property
    def has_review(self) -> bool:
        return self.review is not None


class ProviderAvailability(Base):
    __tablename__ = 'provider_availability'
    __table_args__ = (UniqueConstraint('provider_id', 'day', name='uq_provider_availability_day'),)

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey('providers.id', ondelete='CASCADE'), nullable=False, index=True)
    day = Column(Date, nullable=False)
    is_blocked = Column(Boolean, nullable=False, default=False)
    note = Column(String(255), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )

    provider = relationship('Provider')


class ProviderVerification(Base):
    __tablename__ = 'provider_verifications'
    __table_args__ = (UniqueConstraint('provider_id', 'verification_type', name='uq_provider_verification_type'),)

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey('providers.id', ondelete='CASCADE'), nullable=False, index=True)
    verification_type = Column(
        SqlEnum(
            VerificationType,
            native_enum=False,
            length=20,
            values_callable=lambda enum_class: [item.value for item in enum_class],
        ),
        nullable=False,
    )
    value = Column(String(500), nullable=False)
    status = Column(
        SqlEnum(
            VerificationStatus,
            native_enum=False,
            length=20,
            values_callable=lambda enum_class: [item.value for item in enum_class],
        ),
        nullable=False,
        default=VerificationStatus.PENDING,
    )
    review_reason = Column(String(1000), nullable=True)
    reviewed_by_user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )

    provider = relationship('Provider')
    reviewed_by = relationship('User')


class EmailVerificationToken(Base):
    __tablename__ = 'email_verification_tokens'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class PasswordResetToken(Base):
    __tablename__ = 'password_reset_tokens'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Review(Base):
    __tablename__ = 'reviews'

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey('bookings.id', ondelete='CASCADE'), nullable=False, unique=True)
    tourist_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    provider_id = Column(Integer, ForeignKey('providers.id', ondelete='CASCADE'), nullable=False, index=True)
    rating = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    is_hidden = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    booking = relationship('Booking')
    tourist = relationship('User', foreign_keys=[tourist_id])
    provider = relationship('Provider')
