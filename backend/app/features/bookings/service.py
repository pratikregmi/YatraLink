"""Booking lifecycle and ownership rules. Framework-free: everything comes in through ports."""

from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal

from app.core.clock import to_utc_datetime, utc_now
from app.core.errors import ApplicationError
from app.core.ports import Notifier, UnitOfWork
from app.domain.models import Booking, BookingStatus, User, UserRole
from app.features.bookings.ports import BookableProviders, Bookings, ProviderCalendar

# Same limit as rentals and the booking form.
MAX_BOOKING_DAYS = 60
# Same horizon as guide date search.
MAX_DAYS_AHEAD = 730


def _utc_today() -> date:
    return utc_now().date()


class BookingService:
    def __init__(
        self,
        *,
        uow: UnitOfWork,
        bookings: Bookings,
        providers: BookableProviders,
        availability: ProviderCalendar,
        notifier: Notifier,
        today: Callable[[], date] = _utc_today,
    ):
        self.uow = uow
        self.today = today
        self.notifications = notifier
        self.bookings = bookings
        self.providers = providers
        self.availability = availability

    def list_for_user(self, current_user: User) -> list[Booking]:
        if current_user.role == UserRole.ADMIN:
            return self.bookings.list_all()
        if current_user.provider_profile is not None:
            return self.bookings.list_for_provider(current_user.provider_profile.id)
        return self.bookings.list_for_tourist(current_user.id)

    def get_for_user(self, *, current_user: User, booking_id: int) -> Booking:
        booking = self.bookings.get(booking_id)
        if booking is None:
            raise ApplicationError('Booking not found', 404)
        if current_user.role == UserRole.ADMIN:
            return booking
        owns_as_tourist = booking.tourist_id == current_user.id
        owns_as_provider = booking.provider.user_id == current_user.id
        if not owns_as_tourist and not owns_as_provider:
            raise ApplicationError('Booking not found', 404)
        return booking

    def create(
        self,
        *,
        tourist: User,
        provider_id: int,
        start_date: datetime,
        end_date: datetime,
        notes: str | None = None,
    ) -> Booking:
        if start_date >= end_date:
            raise ApplicationError('Booking end must be after booking start', 400)
        # One day of slack: a traveler west of UTC can still be on the previous calendar day.
        if start_date.date() < self.today() - timedelta(days=1):
            raise ApplicationError('Pick a first day from today onwards.', 400)
        if (end_date.date() - start_date.date()).days > MAX_BOOKING_DAYS:
            raise ApplicationError(f'Requests can cover up to {MAX_BOOKING_DAYS} days. Split longer trips into several requests.', 400)
        if start_date.date() > self.today() + timedelta(days=MAX_DAYS_AHEAD):
            raise ApplicationError('Pick dates within the next two years.', 400)
        provider = self.providers.get_by_id(provider_id, approved_only=True)
        if provider is None:
            raise ApplicationError('Approved provider not found', 404)
        if provider.user_id == tourist.id:
            raise ApplicationError('You cannot book your own provider profile', 400)
        if tourist.role != UserRole.TOURIST:
            raise ApplicationError('Only traveler accounts can request bookings', 403)
        if provider.daily_rate is None:
            raise ApplicationError('Provider has no bookable daily rate', 400)

        day = start_date.date()
        end_day = end_date.date()
        blocked = self.availability.list_for_provider(provider.id, day, end_day)
        blocked_days = {record.day for record in blocked if record.is_blocked}
        current_day = day
        while current_day < end_day:
            if current_day in blocked_days:
                raise ApplicationError('Provider is unavailable for the selected dates', 409)
            current_day += timedelta(days=1)
        if self.bookings.accepted_overlap(provider.id, start_date, end_date) is not None:
            raise ApplicationError('This guide is already booked for some of those dates.', 409)

        days = max((end_date.date() - start_date.date()).days, 1)
        booking = Booking(
            tourist_id=tourist.id,
            provider_id=provider.id,
            status=BookingStatus.REQUESTED,
            start_date=start_date,
            end_date=end_date,
            price_snapshot=Decimal(provider.daily_rate) * days,
            notes=notes.strip() if notes else None,
        )
        self.uow.add(booking)
        self.uow.commit()
        self.uow.refresh(booking)
        self.notifications.booking_requested(booking)
        return booking

    def change_status(self, *, actor: User, booking_id: int, status: BookingStatus) -> Booking:
        booking = self.get_for_user(current_user=actor, booking_id=booking_id)
        is_provider = booking.provider.user_id == actor.id
        is_tourist = booking.tourist_id == actor.id
        if actor.role != UserRole.ADMIN and not is_provider and not is_tourist:
            raise ApplicationError('Booking not found', 404)

        allowed: dict[BookingStatus, set[BookingStatus]] = {
            BookingStatus.REQUESTED: {BookingStatus.ACCEPTED, BookingStatus.DECLINED, BookingStatus.CANCELLED},
            BookingStatus.ACCEPTED: {BookingStatus.CANCELLED, BookingStatus.COMPLETED},
            BookingStatus.DECLINED: set(),
            BookingStatus.CANCELLED: set(),
            BookingStatus.COMPLETED: set(),
        }
        if status not in allowed[booking.status]:
            raise ApplicationError('Invalid booking status transition', 409)
        if status in {BookingStatus.ACCEPTED, BookingStatus.DECLINED, BookingStatus.COMPLETED} and not (is_provider or actor.role == UserRole.ADMIN):
            raise ApplicationError('Only the provider can perform this transition', 403)
        if status == BookingStatus.CANCELLED and not (is_tourist or is_provider or actor.role == UserRole.ADMIN):
            raise ApplicationError('Only the booking participants can cancel', 403)
        if status == BookingStatus.COMPLETED and utc_now() < to_utc_datetime(booking.end_date):
            raise ApplicationError('A booking can only be completed after its end date', 409)
        if status == BookingStatus.ACCEPTED:
            overlap = self.bookings.accepted_overlap(
                booking.provider_id,
                booking.start_date,
                booking.end_date,
                exclude_booking_id=booking.id,
                lock_provider=True,
            )
            if overlap is not None:
                raise ApplicationError('Provider already has an accepted booking in this time range', 409)
        booking.status = status
        self.uow.commit()
        self.uow.refresh(booking)
        self.notifications.booking_status_changed(booking, changed_by_provider=is_provider)
        return booking
