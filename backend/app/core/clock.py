"""Datetime helpers shared by application services."""

from datetime import date, datetime, time, timedelta, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def day_start_utc(day: date, *, days_after: int = 0) -> datetime:
    """Midnight UTC at the start of `day` (plus `days_after`). Bookings use these as their bounds."""
    return datetime.combine(day + timedelta(days=days_after), time.min, tzinfo=timezone.utc)


def to_utc_datetime(value: datetime | None) -> datetime | None:
    """Normalize to an aware UTC datetime. SQLite returns naive datetimes stored as UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
