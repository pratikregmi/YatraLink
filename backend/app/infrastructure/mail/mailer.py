"""Outgoing email adapters.

- ConsoleMailer prints the email (including links) to the server log, for local development.
- SmtpMailer delivers real email through any SMTP provider.
- MemoryMailer keeps messages in-process so tests can read them.
"""

import logging
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from typing import Protocol

from app.config import Settings, get_settings


logger = logging.getLogger('yatraone.mail')


class MailDeliveryError(Exception):
    """Raised when an email could not be handed to the mail server."""


class Mailer(Protocol):
    def send(self, *, recipient: str, subject: str, body: str, html: str | None = None) -> None:
        ...


@dataclass(frozen=True)
class SentMessage:
    recipient: str
    subject: str
    body: str
    html: str | None


class ConsoleMailer:
    def send(self, *, recipient: str, subject: str, body: str, html: str | None = None) -> None:
        divider = '=' * 72
        print(f'\n{divider}\n[mail:console] To: {recipient}\nSubject: {subject}\n\n{body}\n{divider}\n', flush=True)


class MemoryMailer:
    outbox: list[SentMessage] = []

    def send(self, *, recipient: str, subject: str, body: str, html: str | None = None) -> None:
        self.outbox.append(SentMessage(recipient=recipient, subject=subject, body=body, html=html))


class SmtpMailer:
    def __init__(self, settings: Settings):
        self.settings = settings

    def send(self, *, recipient: str, subject: str, body: str, html: str | None = None) -> None:
        settings = self.settings
        message = EmailMessage()
        message['From'] = formataddr((settings.mail_from_name, settings.mail_from_email))
        message['To'] = recipient
        message['Subject'] = subject
        message['Message-ID'] = make_msgid(domain=settings.mail_from_email.rsplit('@', 1)[-1])
        message.set_content(body)
        if html:
            message.add_alternative(html, subtype='html')

        password = settings.smtp_password.get_secret_value() if settings.smtp_password else None
        context = ssl.create_default_context()
        try:
            if settings.smtp_use_ssl:
                server: smtplib.SMTP = smtplib.SMTP_SSL(
                    settings.smtp_host, settings.smtp_port, timeout=settings.smtp_timeout_seconds, context=context,
                )
            else:
                server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=settings.smtp_timeout_seconds)
            with server:
                if not settings.smtp_use_ssl and settings.smtp_use_starttls:
                    server.starttls(context=context)
                if settings.smtp_username and password:
                    server.login(settings.smtp_username, password)
                server.send_message(message)
        except (OSError, smtplib.SMTPException) as error:
            raise MailDeliveryError(f'Could not send email to {recipient}: {error.__class__.__name__}') from error


def get_mailer(settings: Settings | None = None) -> Mailer:
    settings = settings or get_settings()
    backend = settings.mail_backend.lower()
    if backend == 'smtp':
        return SmtpMailer(settings)
    if backend == 'memory':
        return MemoryMailer()
    return ConsoleMailer()
