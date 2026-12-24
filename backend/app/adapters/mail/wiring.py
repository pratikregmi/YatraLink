"""Builds the email adapter for the Notifier port."""

from app.adapters.mail.notifications import EmailNotifier
from app.core.ports import Mailer, Notifier


def build_notifier(mailer: Mailer | None = None) -> Notifier:
    return EmailNotifier(mailer)
