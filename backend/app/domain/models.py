from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import Boolean, Column, Date, DateTime, Enum as SqlEnum, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, false, func
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class UserRole(str, Enum):
    TOURIST = 'TOURIST'
    LOCAL_GUIDE = 'LOCAL_GUIDE'
    PROVIDER = 'PROVIDER'
    ADMIN = 'ADMIN'
    BLOGGER = 'BLOGGER'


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


class BloggerStatus(str, Enum):
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    SUSPENDED = 'suspended'


class BlogPostKind(str, Enum):
    STORY = 'story'  # written by an approved blogger
    GUIDE = 'guide'  # a YatraOne must-visit place guide


class BlogPostStatus(str, Enum):
    DRAFT = 'draft'
    # A traveler's or local guide's story waiting for an admin to review it.
    PENDING = 'pending'
    PUBLISHED = 'published'
    # Sent back by an admin with a note; the author can edit and send it again.
    REJECTED = 'rejected'


class BlogMediaKind(str, Enum):
    IMAGE = 'image'
    VIDEO = 'video'


class VehicleKind(str, Enum):
    MOTORBIKE = 'motorbike'
    SCOOTER = 'scooter'
    CAR = 'car'
    JEEP = 'jeep'


class Transmission(str, Enum):
    MANUAL = 'manual'
    AUTOMATIC = 'automatic'


class RentalStatus(str, Enum):
    REQUESTED = 'requested'
    ACCEPTED = 'accepted'
    DECLINED = 'declined'
    CANCELLED = 'cancelled'
    COMPLETED = 'completed'


class ExperienceCategory(str, Enum):
    COOKING = 'cooking'
    CRAFT = 'craft'
    WALK = 'walk'
    NATURE = 'nature'
    SPIRITUAL = 'spiritual'
    ADVENTURE = 'adventure'
    OTHER = 'other'


class ExperienceStatus(str, Enum):
    """Admin review of a listing. Only APPROVED listings can be public."""

    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'


class ExperienceBookingStatus(str, Enum):
    REQUESTED = 'requested'
    ACCEPTED = 'accepted'
    DECLINED = 'declined'
    CANCELLED = 'cancelled'
    COMPLETED = 'completed'


def _value_enum(enum_class: type[Enum]) -> SqlEnum:
    return SqlEnum(
        enum_class,
        native_enum=False,
        length=20,
        values_callable=lambda items: [item.value for item in items],
    )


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
    blogger_profile = relationship(
        'BloggerProfile',
        back_populates='user',
        uselist=False,
        cascade='all, delete-orphan',
        foreign_keys='BloggerProfile.user_id',
    )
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


class BloggerProfile(Base):
    """A storyteller account. Only approved bloggers can publish or upload."""

    __tablename__ = 'blogger_profiles'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True, index=True)
    status = Column(_value_enum(BloggerStatus), nullable=False, default=BloggerStatus.PENDING, index=True)
    bio = Column(Text, nullable=True)
    home_base = Column(String(120), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by_user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )

    user = relationship('User', back_populates='blogger_profile', foreign_keys=[user_id])

    @property
    def full_name(self) -> str:
        return self.user.full_name if self.user is not None else ''


class BlogPost(Base):
    __tablename__ = 'blog_posts'

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(160), nullable=False, unique=True, index=True)
    kind = Column(_value_enum(BlogPostKind), nullable=False, default=BlogPostKind.STORY, index=True)
    title = Column(String(160), nullable=False)
    excerpt = Column(String(320), nullable=False, default='')
    body = Column(Text, nullable=False, default='')
    destination_slug = Column(String(80), nullable=True, index=True)
    place_slug = Column(String(80), nullable=True)
    # Null for YatraOne guides; set for blogger stories.
    author_user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=True, index=True)
    status = Column(_value_enum(BlogPostStatus), nullable=False, default=BlogPostStatus.DRAFT, index=True)
    is_hidden = Column(Boolean, nullable=False, default=False)
    # Sample content created for local testing; the UI labels it as such.
    is_sample = Column(Boolean, nullable=False, default=False)
    # Bundled, credited photos (frontend asset keys), comma-separated, cover first.
    photo_assets = Column(String(500), nullable=False, default='')
    published_at = Column(DateTime(timezone=True), nullable=True, index=True)
    # Review of stories by travelers and local guides (storytellers publish directly).
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    review_note = Column(Text, nullable=True)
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

    author = relationship('User')
    media = relationship(
        'BlogMedia',
        back_populates='post',
        order_by='(BlogMedia.position, BlogMedia.id)',
    )

    @property
    def author_name(self) -> str | None:
        return self.author.full_name if self.author is not None else None

    @property
    def asset_keys(self) -> list[str]:
        return [key for key in (self.photo_assets or '').split(',') if key]


class BlogMedia(Base):
    """A photo or video uploaded by a blogger. Files live under MEDIA_ROOT."""

    __tablename__ = 'blog_media'

    id = Column(Integer, primary_key=True, index=True)
    owner_user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    post_id = Column(Integer, ForeignKey('blog_posts.id', ondelete='SET NULL'), nullable=True, index=True)
    kind = Column(_value_enum(BlogMediaKind), nullable=False)
    storage_name = Column(String(80), nullable=False, unique=True)
    content_type = Column(String(60), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    caption = Column(String(200), nullable=True)
    position = Column(Integer, nullable=False, default=0)
    is_cover = Column(Boolean, nullable=False, default=False)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )

    post = relationship('BlogPost', back_populates='media')


class Vehicle(Base):
    """A bike, scooter, car or jeep an approved provider offers for rent, at their own daily rate."""

    __tablename__ = 'vehicles'

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey('providers.id', ondelete='RESTRICT'), nullable=False, index=True)
    kind = Column(_value_enum(VehicleKind), nullable=False, index=True)
    title = Column(String(120), nullable=False)
    description = Column(Text, nullable=True)
    seats = Column(Integer, nullable=False)
    transmission = Column(_value_enum(Transmission), nullable=True)
    with_driver = Column(Boolean, nullable=False, default=False)
    # Nepalese rupees per day, set by the provider.
    daily_rate = Column(Numeric(10, 2), nullable=False)
    destination_slug = Column(String(60), nullable=False, index=True)
    pickup_area = Column(String(160), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    # Set by an administrator; the owner cannot switch the listing back on while it is set.
    hidden_by_admin = Column(Boolean, nullable=False, default=False, server_default=false())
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

    provider = relationship('Provider')


class VehicleReservation(Base):
    """A traveler's request to rent a vehicle from the first to the last day (both included)."""

    __tablename__ = 'vehicle_reservations'

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey('vehicles.id', ondelete='RESTRICT'), nullable=False, index=True)
    tourist_id = Column(Integer, ForeignKey('users.id', ondelete='RESTRICT'), nullable=False, index=True)
    status = Column(_value_enum(RentalStatus), nullable=False, default=RentalStatus.REQUESTED, index=True)
    first_day = Column(Date, nullable=False)
    last_day = Column(Date, nullable=False)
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

    vehicle = relationship('Vehicle')
    tourist = relationship('User', foreign_keys=[tourist_id])

    @property
    def days(self) -> int:
        return (self.last_day - self.first_day).days + 1


class Experience(Base):
    """A short local experience a guide runs, such as a cooking class or a heritage walk.
    An admin approves each listing before travelers can see it."""

    __tablename__ = 'experiences'

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey('providers.id', ondelete='RESTRICT'), nullable=False, index=True)
    category = Column(_value_enum(ExperienceCategory), nullable=False, index=True)
    title = Column(String(120), nullable=False)
    summary = Column(String(300), nullable=False)
    description = Column(Text, nullable=False)
    destination_slug = Column(String(60), nullable=False, index=True)
    meeting_point = Column(String(160), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    # Nepalese rupees per person, set by the guide.
    price_per_person = Column(Numeric(10, 2), nullable=False)
    max_group = Column(Integer, nullable=False)
    # Weekdays it runs, Monday = 0, as a comma-separated list such as "0,2,5".
    run_days = Column(String(20), nullable=False)
    start_time = Column(String(5), nullable=True)
    includes = Column(Text, nullable=True)
    status = Column(_value_enum(ExperienceStatus), nullable=False, default=ExperienceStatus.PENDING, index=True)
    review_note = Column(Text, nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    # The guide can pause a listing; an admin can hide one, and only an admin can show it again.
    is_active = Column(Boolean, nullable=False, default=True)
    hidden_by_admin = Column(Boolean, nullable=False, default=False, server_default=false())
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

    provider = relationship('Provider')

    @property
    def weekdays(self) -> list[int]:
        return sorted({int(part) for part in (self.run_days or '').split(',') if part.strip().isdigit()})


class ExperienceBooking(Base):
    """A traveler's request for places on an experience on one day."""

    __tablename__ = 'experience_bookings'

    id = Column(Integer, primary_key=True, index=True)
    experience_id = Column(Integer, ForeignKey('experiences.id', ondelete='RESTRICT'), nullable=False, index=True)
    tourist_id = Column(Integer, ForeignKey('users.id', ondelete='RESTRICT'), nullable=False, index=True)
    day = Column(Date, nullable=False, index=True)
    people = Column(Integer, nullable=False)
    status = Column(
        _value_enum(ExperienceBookingStatus), nullable=False, default=ExperienceBookingStatus.REQUESTED, index=True,
    )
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

    experience = relationship('Experience')
    tourist = relationship('User', foreign_keys=[tourist_id])


class StoryLike(Base):
    """One reader's like on a published story. A reader can like a story once."""

    __tablename__ = 'story_likes'
    __table_args__ = (UniqueConstraint('post_id', 'user_id', name='uq_story_likes_post_user'),)

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey('blog_posts.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )


class StoryComment(Base):
    """A reader's comment on a story, or a reply to one (one level deep).

    Removed comments keep their row so replies under them stay in place; the text is
    cleared and the UI shows that it was removed.
    """

    __tablename__ = 'story_comments'

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey('blog_posts.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey('story_comments.id', ondelete='CASCADE'), nullable=True, index=True)
    body = Column(Text, nullable=False, default='')
    removed_at = Column(DateTime(timezone=True), nullable=True)
    removed_by_user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    author = relationship('User', foreign_keys=[user_id])
    post = relationship('BlogPost')

    @property
    def is_removed(self) -> bool:
        return self.removed_at is not None


class TripPlan(Base):
    """A traveler's own day-by-day plan. Only its owner can change it. It stays private unless the
    owner turns on a share link: then anyone holding `share_token` can read it."""

    __tablename__ = 'trip_plans'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    title = Column(String(120), nullable=False)
    start_date = Column(Date, nullable=True)
    day_count = Column(Integer, nullable=False, default=3)
    notes = Column(Text, nullable=False, default='')
    # Random and unguessable; None while sharing is off.
    share_token = Column(String(64), nullable=True, unique=True, index=True)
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

    owner = relationship('User')
    items = relationship(
        'TripPlanItem',
        back_populates='plan',
        cascade='all, delete-orphan',
        order_by='TripPlanItem.position',
    )


class TripPlanItem(Base):
    """One thing in a plan: a destination, stay, guide, vehicle, community, dish or a note.

    `day` is 1-based; no day means the item sits in the plan's ideas list. `ref` is the
    slug or id of what it points to and is looked up again on every read, so a listing
    that is later hidden shows as no longer available instead of stale details.
    """

    __tablename__ = 'trip_plan_items'

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey('trip_plans.id', ondelete='CASCADE'), nullable=False, index=True)
    day = Column(Integer, nullable=True)
    position = Column(Integer, nullable=False, default=0)
    kind = Column(String(20), nullable=False)
    ref = Column(String(80), nullable=False, default='')
    note = Column(Text, nullable=False, default='')
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )

    plan = relationship('TripPlan', back_populates='items')


class Conversation(Base):
    """A private message thread between one traveler and one provider (guide, driver, owner).

    Travelers start it; there is one thread per traveler and provider. Each side's last read
    time drives the unread counts.
    """

    __tablename__ = 'conversations'
    __table_args__ = (UniqueConstraint('tourist_user_id', 'provider_id', name='uq_conversations_tourist_provider'),)

    id = Column(Integer, primary_key=True, index=True)
    tourist_user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    provider_id = Column(Integer, ForeignKey('providers.id', ondelete='CASCADE'), nullable=False, index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )
    last_message_at = Column(DateTime(timezone=True), nullable=True, index=True)
    tourist_last_read_at = Column(DateTime(timezone=True), nullable=True)
    provider_last_read_at = Column(DateTime(timezone=True), nullable=True)

    tourist = relationship('User')
    provider = relationship('Provider')


class ConversationMessage(Base):
    """One message in a conversation. Reported messages are what administrators can see.

    Removed messages keep their row (the text is cleared) so the thread stays in order.
    """

    __tablename__ = 'conversation_messages'

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id', ondelete='CASCADE'), nullable=False, index=True)
    sender_user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    body = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    reported_at = Column(DateTime(timezone=True), nullable=True, index=True)
    reported_by_user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    removed_at = Column(DateTime(timezone=True), nullable=True)
    removed_by_user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)

    conversation = relationship('Conversation')
    sender = relationship('User', foreign_keys=[sender_user_id])

    @property
    def is_removed(self) -> bool:
        return self.removed_at is not None
