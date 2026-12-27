"""Email adapter for the Notifier port: account, booking and profile emails.

Event notices are best effort: a failed delivery is logged and never blocks the action
that triggered it.
"""

import logging
from datetime import timedelta

from app.config import get_settings
from app.adapters.mail.mailer import MailDeliveryError, Mailer, get_mailer
from app.adapters.mail.templates import notification_email, verification_email
from app.domain.models import (
    BloggerProfile,
    BloggerStatus,
    Booking,
    BookingStatus,
    ExperienceBookingStatus,
    Provider,
    ProviderStatus,
    RentalStatus,
    VehicleReservation,
)

logger = logging.getLogger(__name__)


def _day(value) -> str:
    return value.strftime('%d %b %Y')


def _last_day(booking: Booking) -> str:
    # Bookings end at midnight after the last included day.
    end = booking.end_date
    if end.hour == 0 and end.minute == 0 and end.date() > booking.start_date.date():
        end = end - timedelta(days=1)
    return _day(end)


class EmailNotifier:
    def __init__(self, mailer: Mailer | None = None):
        self.settings = get_settings()
        self.mailer = mailer or get_mailer(self.settings)

    def _link(self, path: str) -> str:
        return f'{self.settings.public_frontend_url}{path}'

    def _send(self, *, recipient: str, content) -> None:
        try:
            self.mailer.send(recipient=recipient, subject=content.subject, body=content.text, html=content.html)
        except MailDeliveryError:
            logger.exception('Notification delivery failed for %s', content.subject)

    def booking_requested(self, booking: Booking) -> None:
        guide = booking.provider.user
        dates = f'{_day(booking.start_date)} to {_last_day(booking)}'
        paragraphs = [f'{booking.tourist.full_name} has requested a booking with you for {dates}.']
        if booking.notes:
            paragraphs.append(f'Their message: “{booking.notes}”')
        paragraphs.append('Open your guide dashboard to accept or decline the request.')
        self._send(
            recipient=guide.email,
            content=notification_email(
                full_name=guide.full_name,
                subject=f'New booking request from {booking.tourist.full_name}',
                headline='You have a new booking request',
                paragraphs=paragraphs,
                button_label='Review the request',
                link=self._link('/guide'),
            ),
        )

    def booking_status_changed(self, booking: Booking, *, changed_by_provider: bool) -> None:
        dates = f'{_day(booking.start_date)} to {_last_day(booking)}'
        guide = booking.provider.user
        tourist = booking.tourist
        if changed_by_provider:
            messages = {
                BookingStatus.ACCEPTED: ('confirmed your booking', 'Your booking is confirmed'),
                BookingStatus.DECLINED: ('declined your booking request', 'Your booking request was declined'),
                BookingStatus.CANCELLED: ('cancelled your booking', 'Your booking was cancelled'),
                BookingStatus.COMPLETED: ('marked your trip as completed', 'How was your trip?'),
            }
            if booking.status not in messages:
                return
            action, headline = messages[booking.status]
            paragraphs = [f'{guide.full_name} has {action} for {dates}.']
            if booking.status == BookingStatus.COMPLETED:
                paragraphs.append('You can now leave a review to help other travelers.')
            self._send(
                recipient=tourist.email,
                content=notification_email(
                    full_name=tourist.full_name,
                    subject=f'{headline} · YatraOne',
                    headline=headline,
                    paragraphs=paragraphs,
                    button_label='Open My trips',
                    link=self._link('/trips'),
                ),
            )
        elif booking.status == BookingStatus.CANCELLED:
            self._send(
                recipient=guide.email,
                content=notification_email(
                    full_name=guide.full_name,
                    subject=f'{tourist.full_name} cancelled their booking',
                    headline='A booking was cancelled',
                    paragraphs=[f'{tourist.full_name} cancelled their booking for {dates}.'],
                    button_label='Open your dashboard',
                    link=self._link('/guide'),
                ),
            )

    def rental_requested(self, reservation: VehicleReservation) -> None:
        owner = reservation.vehicle.provider.user
        tourist = reservation.tourist
        dates = f'{_day(reservation.first_day)} to {_day(reservation.last_day)}'
        paragraphs = [f'{tourist.full_name} would like to rent your {reservation.vehicle.title} from {dates}.']
        if reservation.notes:
            paragraphs.append(f'Their message: “{reservation.notes}”')
        paragraphs.append('Open your dashboard to accept or decline the request.')
        self._send(
            recipient=owner.email,
            content=notification_email(
                full_name=owner.full_name,
                subject=f'Rental request for your {reservation.vehicle.title}',
                headline='You have a new rental request',
                paragraphs=paragraphs,
                button_label='Review the request',
                link=self._link('/guide'),
            ),
        )

    def rental_status_changed(self, reservation: VehicleReservation, *, changed_by_owner: bool) -> None:
        owner = reservation.vehicle.provider.user
        tourist = reservation.tourist
        title = reservation.vehicle.title
        dates = f'{_day(reservation.first_day)} to {_day(reservation.last_day)}'
        if changed_by_owner:
            messages = {
                RentalStatus.ACCEPTED: ('confirmed your rental of', 'Your rental is confirmed'),
                RentalStatus.DECLINED: ('declined your request for', 'Your rental request was declined'),
                RentalStatus.CANCELLED: ('cancelled your rental of', 'Your rental was cancelled'),
                RentalStatus.COMPLETED: ('marked as returned', 'Your rental is complete'),
            }
            if reservation.status not in messages:
                return
            action, headline = messages[reservation.status]
            self._send(
                recipient=tourist.email,
                content=notification_email(
                    full_name=tourist.full_name,
                    subject=f'{headline} · YatraOne',
                    headline=headline,
                    paragraphs=[f'{owner.full_name} has {action} the {title} for {dates}.'],
                    button_label='Open My trips',
                    link=self._link('/trips'),
                ),
            )
        elif reservation.status == RentalStatus.CANCELLED:
            self._send(
                recipient=owner.email,
                content=notification_email(
                    full_name=owner.full_name,
                    subject=f'{tourist.full_name} cancelled a rental',
                    headline='A rental was cancelled',
                    paragraphs=[f'{tourist.full_name} cancelled their rental of your {title} for {dates}.'],
                    button_label='Open your dashboard',
                    link=self._link('/guide'),
                ),
            )

    def provider_reviewed(self, provider: Provider) -> None:
        guide = provider.user
        copy = {
            ProviderStatus.APPROVED: (
                'Your guide profile is live',
                ['Your profile has been approved and travelers can now find you in the places you cover.'],
            ),
            ProviderStatus.REJECTED: (
                'Your guide profile needs changes',
                ['Your profile was not approved yet. Update it from your dashboard and it will be reviewed again.'],
            ),
            ProviderStatus.SUSPENDED: (
                'Your guide profile is paused',
                ['Your profile is currently hidden from travelers. Contact YatraOne support for details.'],
            ),
        }
        if provider.status not in copy:
            return
        headline, paragraphs = copy[provider.status]
        self._send(
            recipient=guide.email,
            content=notification_email(
                full_name=guide.full_name,
                subject=f'{headline} · YatraOne',
                headline=headline,
                paragraphs=paragraphs,
                button_label='Open your dashboard',
                link=self._link('/guide'),
            ),
        )

    def blogger_reviewed(self, profile: BloggerProfile) -> None:
        writer = profile.user
        copy = {
            BloggerStatus.APPROVED: (
                'You can now publish stories',
                ['Your storyteller account has been approved. Share your photos, videos and travel stories from Nepal.'],
            ),
            BloggerStatus.REJECTED: (
                'Your storyteller account was not approved',
                ['Your account was not approved for publishing. Contact YatraOne support if you think this is a mistake.'],
            ),
            BloggerStatus.SUSPENDED: (
                'Your stories are paused',
                ['Your stories are currently hidden and publishing is paused. Contact YatraOne support for details.'],
            ),
        }
        if writer is None or profile.status not in copy:
            return
        headline, paragraphs = copy[profile.status]
        self._send(
            recipient=writer.email,
            content=notification_email(
                full_name=writer.full_name,
                subject=f'{headline} · YatraOne',
                headline=headline,
                paragraphs=paragraphs,
                button_label='Open your stories',
                link=self._link('/blogger'),
            ),
        )

    def story_reviewed(self, post, *, approved: bool, note: str | None) -> None:
        writer = post.author
        if writer is None or not writer.is_active:
            return
        if approved:
            headline = 'Your story is published'
            paragraphs = [f'“{post.title}” has been reviewed and is now live on YatraOne. Thank you for sharing your trip.']
            label, link = 'Read your story', self._link(f'/blogs/{post.slug}')
        else:
            headline = 'Your story needs a few changes'
            paragraphs = [f'“{post.title}” was reviewed but isn’t published yet.']
            if note:
                paragraphs.append(f'Note from the reviewer: “{note}”')
            paragraphs.append('Edit the story and send it for review again when you’re ready.')
            label, link = 'Edit your story', self._link(f'/blogger/posts/{post.id}')
        self._send(
            recipient=writer.email,
            content=notification_email(
                full_name=writer.full_name,
                subject=f'{headline} · YatraOne',
                headline=headline,
                paragraphs=paragraphs,
                button_label=label,
                link=link,
            ),
        )

    def experience_reviewed(self, experience, *, approved: bool, note: str | None) -> None:
        guide = experience.provider.user
        if guide is None or not guide.is_active:
            return
        if approved:
            headline = 'Your experience is approved'
            paragraphs = [f'“{experience.title}” has been reviewed. Travelers can find it once your guide profile is live and the listing is switched on.']
        else:
            headline = 'Your experience needs a few changes'
            paragraphs = [f'“{experience.title}” was reviewed but isn’t live yet.']
            if note:
                paragraphs.append(f'Note from the reviewer: “{note}”')
            paragraphs.append('Edit the listing and it will be reviewed again.')
        self._send(
            recipient=guide.email,
            content=notification_email(
                full_name=guide.full_name,
                subject=f'{headline} · YatraOne',
                headline=headline,
                paragraphs=paragraphs,
                button_label='Open your dashboard',
                link=self._link('/guide'),
            ),
        )

    def experience_requested(self, booking) -> None:
        experience = booking.experience
        guide = experience.provider.user
        tourist = booking.tourist
        people = f'{booking.people} {"person" if booking.people == 1 else "people"}'
        paragraphs = [f'{tourist.full_name} would like to join “{experience.title}” on {_day(booking.day)} ({people}).']
        if booking.notes:
            paragraphs.append(f'Their message: “{booking.notes}”')
        paragraphs.append('Open your dashboard to accept or decline the request.')
        self._send(
            recipient=guide.email,
            content=notification_email(
                full_name=guide.full_name,
                subject=f'Request for {experience.title}',
                headline='You have a new experience request',
                paragraphs=paragraphs,
                button_label='Review the request',
                link=self._link('/guide'),
            ),
        )

    def experience_booking_status_changed(self, booking, *, changed_by_owner: bool) -> None:
        experience = booking.experience
        guide = experience.provider.user
        tourist = booking.tourist
        when = _day(booking.day)
        if changed_by_owner:
            messages = {
                ExperienceBookingStatus.ACCEPTED: ('confirmed your place on', 'Your experience is confirmed'),
                ExperienceBookingStatus.DECLINED: ('could not take your request for', 'Your experience request was declined'),
                ExperienceBookingStatus.CANCELLED: ('cancelled your place on', 'Your experience was cancelled'),
            }
            if booking.status not in messages:
                return
            action, headline = messages[booking.status]
            self._send(
                recipient=tourist.email,
                content=notification_email(
                    full_name=tourist.full_name,
                    subject=f'{headline} · YatraOne',
                    headline=headline,
                    paragraphs=[f'{guide.full_name} {action} “{experience.title}” on {when}.'],
                    button_label='Open My trips',
                    link=self._link('/trips'),
                ),
            )
        elif booking.status == ExperienceBookingStatus.CANCELLED:
            self._send(
                recipient=guide.email,
                content=notification_email(
                    full_name=guide.full_name,
                    subject=f'{tourist.full_name} cancelled an experience',
                    headline='An experience booking was cancelled',
                    paragraphs=[f'{tourist.full_name} cancelled their place on “{experience.title}” on {when}.'],
                    button_label='Open your dashboard',
                    link=self._link('/guide'),
                ),
            )

    def message_received(self, conversation, *, sender, recipient, preview: str) -> None:
        if recipient is None or not recipient.is_active:
            return
        short = preview if len(preview) <= 280 else preview[:277].rstrip() + '…'
        self._send(
            recipient=recipient.email,
            content=notification_email(
                full_name=recipient.full_name,
                subject=f'New message from {sender.full_name} · YatraOne',
                headline=f'{sender.full_name} sent you a message',
                paragraphs=[
                    f'“{short}”',
                    'Reply on YatraOne so your conversation stays in one place. Never share passwords or pay outside an agreed booking.',
                ],
                button_label='Open your messages',
                link=self._link(f'/messages/{conversation.id}'),
            ),
        )

    def email_verification(self, user, *, link: str, expires_hours: int) -> None:
        content = verification_email(full_name=user.full_name, role=user.role, link=link, expires_hours=expires_hours)
        try:
            self.mailer.send(recipient=user.email, subject=content.subject, body=content.text, html=content.html)
        except MailDeliveryError:
            logger.exception('Verification email delivery failed for user_id=%s', user.id)

    def password_reset(self, user, *, raw_token: str) -> None:
        hours = self.settings.password_reset_token_expire_hours
        self._send(
            recipient=user.email,
            content=notification_email(
                full_name=user.full_name,
                subject='Reset your YatraOne password',
                headline='Choose a new password',
                paragraphs=[
                    'Someone asked to reset the password for your YatraOne account. If it was you, use the button below.',
                    f'The link works once and stops working after {hours} hour{"" if hours == 1 else "s"}. '
                    'Setting a new password signs you out on every device.',
                    'If you didn’t ask for this, ignore this email. Your password stays the same.',
                ],
                button_label='Choose a new password',
                link=self._link(f'/reset-password?token={raw_token}'),
            ),
        )
