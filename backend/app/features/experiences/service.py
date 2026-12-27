"""Local experiences: guides list short experiences (a cooking class, a pottery session, a
heritage walk) at their own price per person. An admin approves each listing before
travelers can see it. Travelers request places for a day; the guide accepts or declines.
Framework-free: everything comes in through ports.

Nothing here invents a listing or a number: the public list only shows experiences an
approved guide wrote and an admin approved, and places left are counted from accepted
bookings.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.core.errors import ApplicationError
from app.core.ports import Notifier, UnitOfWork
from app.domain.models import (
    Experience,
    ExperienceBooking,
    ExperienceBookingStatus,
    ExperienceCategory,
    ExperienceStatus,
    ProviderStatus,
    User,
    UserRole,
)
from app.features.admin.ports import AuditLog
from app.features.experiences.ports import (
    ExperienceBookings,
    ExperienceProviders,
    Experiences,
    KnownDestinations,
    TrustLevels,
)

MIN_DURATION = 30
MAX_DURATION = 12 * 60
MAX_GROUP = 30
MAX_PRICE = Decimal('1000000')
# Same horizon as guide bookings and rentals.
MAX_DAYS_AHEAD = 730
MAX_REVIEW_NOTE = 500
# Keeps one guide from flooding the review queue.
MAX_WAITING_PER_PROVIDER = 10

TRANSITIONS: dict[ExperienceBookingStatus, set[ExperienceBookingStatus]] = {
    ExperienceBookingStatus.REQUESTED: {
        ExperienceBookingStatus.ACCEPTED,
        ExperienceBookingStatus.DECLINED,
        ExperienceBookingStatus.CANCELLED,
    },
    ExperienceBookingStatus.ACCEPTED: {ExperienceBookingStatus.CANCELLED, ExperienceBookingStatus.COMPLETED},
    ExperienceBookingStatus.DECLINED: set(),
    ExperienceBookingStatus.CANCELLED: set(),
    ExperienceBookingStatus.COMPLETED: set(),
}


@dataclass(frozen=True)
class ExperienceDetails:
    category: ExperienceCategory
    title: str
    summary: str
    description: str
    destination_slug: str
    meeting_point: str
    duration_minutes: int
    price_per_person: Decimal
    max_group: int
    weekdays: list[int]
    start_time: str | None
    includes: str | None


@dataclass(frozen=True)
class PublicExperience:
    experience: Experience
    trust_level: str


@dataclass(frozen=True)
class DayPlaces:
    day: date
    runs: bool
    places_left: int


def is_public(experience: Experience) -> bool:
    provider = experience.provider
    return (
        experience.status == ExperienceStatus.APPROVED
        and experience.is_active
        and not experience.hidden_by_admin
        and provider is not None
        and provider.status == ProviderStatus.APPROVED
        and provider.user is not None
        and provider.user.is_active
    )


def _clean(value: str | None) -> str | None:
    return value.strip() if value and value.strip() else None


class ExperienceService:
    def __init__(
        self,
        *,
        uow: UnitOfWork,
        experiences: Experiences,
        bookings: ExperienceBookings,
        providers: ExperienceProviders,
        trust: TrustLevels,
        destinations: KnownDestinations,
        notifier: Notifier,
        audit: AuditLog,
        today=date.today,
    ):
        self.uow = uow
        self.experiences = experiences
        self.bookings = bookings
        self.providers = providers
        self.trust = trust
        self.destinations = destinations
        self.notifier = notifier
        self.audit = audit
        self.today = today

    def _with_trust(self, items: list[Experience]) -> list[PublicExperience]:
        levels = self.trust.trust_levels(sorted({item.provider_id for item in items}))
        return [PublicExperience(item, levels.get(item.provider_id, 'unverified')) for item in items]

    # ---------- public ----------

    def public_experiences(
        self, *, destination: str | None = None, category: ExperienceCategory | None = None,
    ) -> list[PublicExperience]:
        items = [item for item in self.experiences.list_public(destination_slug=destination, category=category) if is_public(item)]
        return self._with_trust(items)

    def public_experience(self, experience_id: int) -> PublicExperience:
        experience = self.experiences.get(experience_id)
        if experience is None or not is_public(experience):
            raise ApplicationError('Experience not found', 404)
        return self._with_trust([experience])[0]

    def _check_day(self, experience: Experience, day: date) -> None:
        # One day of slack, as for guide bookings: it can still be yesterday for a traveler west of the server.
        if day < self.today() - timedelta(days=1):
            raise ApplicationError('Pick a day from today onwards', 400)
        if day > self.today() + timedelta(days=MAX_DAYS_AHEAD):
            raise ApplicationError('Pick a day within the next two years', 400)
        if day.weekday() not in experience.weekdays:
            raise ApplicationError('This experience does not run on that day of the week', 400)

    def places_on(self, experience_id: int, day: date) -> DayPlaces:
        experience = self.public_experience(experience_id).experience
        if day.weekday() not in experience.weekdays:
            return DayPlaces(day=day, runs=False, places_left=0)
        taken = self.bookings.accepted_people(experience.id, day)
        return DayPlaces(day=day, runs=True, places_left=max(experience.max_group - taken, 0))

    # ---------- guide: own listings ----------

    def _provider_for(self, user: User):
        provider = self.providers.get_by_user_id(user.id) if user.role in {UserRole.LOCAL_GUIDE, UserRole.PROVIDER} else None
        if provider is None:
            raise ApplicationError('Set up your guide profile before listing experiences', 403)
        return provider

    def _validate(self, details: ExperienceDetails) -> None:
        if len(details.title.strip()) < 5:
            raise ApplicationError('Give the experience a title of at least 5 characters', 400)
        if len(details.summary.strip()) < 20:
            raise ApplicationError('Write a one-line summary of at least 20 characters', 400)
        if len(details.description.strip()) < 80:
            raise ApplicationError('Describe what travelers will do, in at least 80 characters', 400)
        if not details.meeting_point.strip():
            raise ApplicationError('Say where travelers meet you', 400)
        if self.destinations.get(details.destination_slug) is None:
            raise ApplicationError('Unknown destination', 400)
        if not MIN_DURATION <= details.duration_minutes <= MAX_DURATION:
            raise ApplicationError('An experience lasts from 30 minutes to 12 hours', 400)
        if not 1 <= details.max_group <= MAX_GROUP:
            raise ApplicationError(f'A group can be 1 to {MAX_GROUP} people', 400)
        if not Decimal('0') < details.price_per_person <= MAX_PRICE:
            raise ApplicationError('Set a price per person above zero', 400)
        if not details.weekdays or any(day not in range(7) for day in details.weekdays):
            raise ApplicationError('Choose at least one day of the week it runs', 400)

    def _apply(self, experience: Experience, details: ExperienceDetails) -> None:
        experience.category = details.category
        experience.title = details.title.strip()
        experience.summary = details.summary.strip()
        experience.description = details.description.strip()
        experience.destination_slug = details.destination_slug
        experience.meeting_point = details.meeting_point.strip()
        experience.duration_minutes = details.duration_minutes
        experience.price_per_person = details.price_per_person
        experience.max_group = details.max_group
        experience.run_days = ','.join(str(day) for day in sorted(set(details.weekdays)))
        experience.start_time = _clean(details.start_time)
        experience.includes = _clean(details.includes)

    def _submit(self, experience: Experience) -> None:
        """Every new listing, and every edit, waits for an admin before travelers see it."""
        experience.status = ExperienceStatus.PENDING
        experience.submitted_at = datetime.now(timezone.utc)
        experience.review_note = None

    def my_experiences(self, user: User) -> list[Experience]:
        return self.experiences.list_for_provider(self._provider_for(user).id)

    def add_experience(self, user: User, details: ExperienceDetails) -> Experience:
        provider = self._provider_for(user)
        self._validate(details)
        waiting = sum(1 for item in self.experiences.list_for_provider(provider.id) if item.status == ExperienceStatus.PENDING)
        if waiting >= MAX_WAITING_PER_PROVIDER:
            raise ApplicationError(f'You already have {MAX_WAITING_PER_PROVIDER} experiences waiting for review', 429)
        experience = Experience(provider_id=provider.id, is_active=True, hidden_by_admin=False)
        self._apply(experience, details)
        self._submit(experience)
        self.uow.add(experience)
        self.uow.commit()
        self.uow.refresh(experience)
        return experience

    def _own(self, user: User, experience_id: int) -> Experience:
        provider = self._provider_for(user)
        experience = self.experiences.get(experience_id)
        if experience is None or experience.provider_id != provider.id:
            raise ApplicationError('Experience not found', 404)
        return experience

    def update_experience(self, user: User, experience_id: int, details: ExperienceDetails) -> Experience:
        experience = self._own(user, experience_id)
        self._validate(details)
        self._apply(experience, details)
        self._submit(experience)
        self.uow.commit()
        self.uow.refresh(experience)
        return experience

    def set_active(self, user: User, experience_id: int, active: bool) -> Experience:
        """Pausing or resuming changes nothing travelers read, so it needs no review."""
        experience = self._own(user, experience_id)
        experience.is_active = active
        self.uow.commit()
        self.uow.refresh(experience)
        return experience

    # ---------- admin ----------

    def _require_admin(self, actor: User) -> None:
        if actor.role != UserRole.ADMIN:
            raise ApplicationError('Administrator access required', 403)

    def admin_experiences(self) -> list[PublicExperience]:
        return self._with_trust(self.experiences.list_all())

    def review_queue(self) -> list[PublicExperience]:
        return self._with_trust(self.experiences.list_waiting())

    def review(self, *, actor: User, experience_id: int, approve: bool, note: str | None) -> PublicExperience:
        self._require_admin(actor)
        experience = self.experiences.get(experience_id)
        if experience is None or experience.status != ExperienceStatus.PENDING:
            raise ApplicationError('This experience is not waiting for review. It may have been edited or reviewed already.', 409)
        note = _clean(note)
        if note and len(note) > MAX_REVIEW_NOTE:
            raise ApplicationError(f'Keep the note under {MAX_REVIEW_NOTE} characters', 422)
        if not approve and not note:
            raise ApplicationError('Tell the guide what to change before sending the listing back', 422)
        experience.status = ExperienceStatus.APPROVED if approve else ExperienceStatus.REJECTED
        experience.review_note = None if approve else note
        experience.reviewed_at = datetime.now(timezone.utc)
        self.audit.add(
            actor.id,
            'experience.approved' if approve else 'experience.sent_back',
            experience.provider.user_id,
            {'experience_id': experience.id, 'title': experience.title},
        )
        self.uow.commit()
        experience = self.experiences.get(experience_id)
        self.notifier.experience_reviewed(experience, approved=approve, note=note)
        return self._with_trust([experience])[0]

    def set_hidden_by_admin(self, *, actor: User, experience_id: int, hidden: bool) -> PublicExperience:
        self._require_admin(actor)
        experience = self.experiences.get(experience_id)
        if experience is None:
            raise ApplicationError('Experience not found', 404)
        if experience.hidden_by_admin != hidden:
            experience.hidden_by_admin = hidden
            self.audit.add(
                actor.id,
                'experience.hidden' if hidden else 'experience.shown',
                experience.provider.user_id,
                {'experience_id': experience.id, 'title': experience.title},
            )
            self.uow.commit()
        return self._with_trust([self.experiences.get(experience_id)])[0]

    # ---------- bookings ----------

    def request(self, *, tourist: User, experience_id: int, day: date, people: int, notes: str | None) -> ExperienceBooking:
        if tourist.role != UserRole.TOURIST:
            raise ApplicationError('Only traveler accounts can book experiences', 403)
        experience = self.public_experience(experience_id).experience
        if experience.provider.user_id == tourist.id:
            raise ApplicationError('You cannot book your own experience', 400)
        self._check_day(experience, day)
        if not 1 <= people <= experience.max_group:
            raise ApplicationError(f'This experience takes 1 to {experience.max_group} people', 400)
        if self.bookings.open_request(experience.id, tourist.id, day) is not None:
            raise ApplicationError('You already have a request for this experience on that day', 409)
        left = experience.max_group - self.bookings.accepted_people(experience.id, day)
        if people > left:
            message = 'This day is full. Try another day.' if left <= 0 else f'Only {left} {"place is" if left == 1 else "places are"} left on that day'
            raise ApplicationError(message, 409)
        booking = ExperienceBooking(
            experience_id=experience.id,
            tourist_id=tourist.id,
            day=day,
            people=people,
            status=ExperienceBookingStatus.REQUESTED,
            price_snapshot=Decimal(experience.price_per_person) * people,
            notes=_clean(notes),
        )
        self.uow.add(booking)
        self.uow.commit()
        self.uow.refresh(booking)
        self.notifier.experience_requested(booking)
        return booking

    def bookings_for(self, user: User) -> list[ExperienceBooking]:
        if user.role == UserRole.ADMIN:
            return self.bookings.list_all()
        if user.role == UserRole.TOURIST:
            return self.bookings.list_for_tourist(user.id)
        provider = self.providers.get_by_user_id(user.id)
        return self.bookings.list_for_provider(provider.id) if provider is not None else []

    def change_status(self, *, actor: User, booking_id: int, status: ExperienceBookingStatus) -> ExperienceBooking:
        booking = self.bookings.get(booking_id)
        if booking is None:
            raise ApplicationError('Booking not found', 404)
        is_owner = booking.experience.provider.user_id == actor.id
        is_tourist = booking.tourist_id == actor.id
        is_admin = actor.role == UserRole.ADMIN
        if not (is_owner or is_tourist or is_admin):
            raise ApplicationError('Booking not found', 404)
        if status not in TRANSITIONS[booking.status]:
            raise ApplicationError('This booking can no longer change that way', 409)
        owner_only = {ExperienceBookingStatus.ACCEPTED, ExperienceBookingStatus.DECLINED, ExperienceBookingStatus.COMPLETED}
        if status in owner_only and not (is_owner or is_admin):
            raise ApplicationError('Only the guide running this experience can do this', 403)
        if status == ExperienceBookingStatus.COMPLETED and self.today() <= booking.day:
            raise ApplicationError('An experience can be marked done after its day', 409)
        if status == ExperienceBookingStatus.ACCEPTED:
            if booking.experience.hidden_by_admin:
                raise ApplicationError('This listing was hidden by YatraOne, so it cannot take bookings', 409)
            taken = self.bookings.accepted_people(
                booking.experience_id, booking.day, exclude_booking_id=booking.id, lock_experience=True,
            )
            left = booking.experience.max_group - taken
            if booking.people > left:
                raise ApplicationError(f'Only {max(left, 0)} places are left on that day, so this request no longer fits', 409)
        booking.status = status
        if is_admin and not (is_owner or is_tourist):
            self.audit.add(
                actor.id,
                'experience_booking.status_changed',
                booking.tourist_id,
                {'booking_id': booking.id, 'status': status.value},
            )
        self.uow.commit()
        self.uow.refresh(booking)
        self.notifier.experience_booking_status_changed(booking, changed_by_owner=is_owner)
        return booking
