"""Ports shared by every feature: what the application layer needs from the outside world.

Application services depend only on these interfaces. Adapters in `app/adapters`
implement them (SQLAlchemy, SMTP, Argon2, JWT), and each feature's `wiring.py`
plugs the adapters in. Nothing here imports a framework.
"""

from typing import Any, Protocol


class UnitOfWork(Protocol):
    """One business transaction. Repositories of the same request share it."""

    def add(self, entity: Any) -> None: ...

    def delete(self, entity: Any) -> None: ...

    def flush(self) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...

    def refresh(self, entity: Any) -> None: ...

    def expire_all(self) -> None: ...


class MailDeliveryError(Exception):
    """Raised when an email could not be handed to the mail server."""


class Mailer(Protocol):
    def send(self, *, recipient: str, subject: str, body: str, html: str | None = None) -> None: ...


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password: str, password_hash: str) -> bool: ...


class SessionTokenIssuer(Protocol):
    def access_token(self, subject: str) -> str: ...

    def refresh_token(self, subject: str) -> str: ...

    def decode_refresh_token(self, token: str) -> dict[str, object]: ...


class Notifier(Protocol):
    """Emails sent because something happened. Delivery problems never undo the action."""

    def booking_requested(self, booking: Any) -> None: ...

    def booking_status_changed(self, booking: Any, *, changed_by_provider: bool) -> None: ...

    def provider_reviewed(self, provider: Any) -> None: ...

    def blogger_reviewed(self, profile: Any) -> None: ...

    def email_verification(self, user: Any, *, link: str, expires_hours: int) -> None: ...

    def password_reset(self, user: Any, *, raw_token: str) -> None: ...
