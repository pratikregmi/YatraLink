"""Services run on in-memory fakes of their ports: no database, no mail server."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.core.errors import ApplicationError
from app.domain.models import BookingStatus, ProviderStatus, UserRole
from app.features.bookings.service import BookingService
from app.features.explore.static_catalog import StaticDestinationCatalog
from app.features.stays.catalog import Stay
from app.features.stays.service import StayService


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.added: list[object] = []
        self.commits = 0

    def add(self, entity) -> None:
        self.added.append(entity)

    def delete(self, entity) -> None: ...

    def flush(self) -> None: ...

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None: ...

    def refresh(self, entity) -> None: ...

    def expire_all(self) -> None: ...


class FakeNotifier:
    def __init__(self) -> None:
        self.events: list[str] = []

    def booking_requested(self, booking) -> None:
        self.events.append('requested')

    def booking_status_changed(self, booking, *, changed_by_provider: bool) -> None:
        self.events.append(f'status:{booking.status.value}')


class FakeProviders:
    def __init__(self, provider) -> None:
        self.provider = provider

    def get_by_id(self, provider_id: int, *, approved_only: bool = False):
        if provider_id != self.provider.id or (approved_only and self.provider.status != ProviderStatus.APPROVED):
            return None
        return self.provider


class FakeCalendar:
    def __init__(self, blocked: set[date]) -> None:
        self.blocked = blocked

    def list_for_provider(self, provider_id: int, start=None, end=None):
        return [SimpleNamespace(day=day, is_blocked=True) for day in self.blocked]


class NoBookings:
    def get(self, booking_id): return None
    def list_all(self): return []
    def list_for_tourist(self, tourist_id): return []
    def list_for_provider(self, provider_id): return []
    def accepted_overlap(self, *args, **kwargs): return None


def booking_service(blocked: set[date] | None = None):
    provider = SimpleNamespace(id=7, user_id=70, status=ProviderStatus.APPROVED, daily_rate=Decimal('40'))
    uow, notifier = FakeUnitOfWork(), FakeNotifier()
    service = BookingService(
        uow=uow,
        bookings=NoBookings(),
        providers=FakeProviders(provider),
        availability=FakeCalendar(blocked or set()),
        notifier=notifier,
        today=lambda: date(2027, 3, 1),
    )
    return service, uow, notifier


TOURIST = SimpleNamespace(id=1, role=UserRole.TOURIST)
START = datetime(2027, 3, 10, tzinfo=timezone.utc)


def test_booking_request_prices_days_and_notifies_without_a_database() -> None:
    service, uow, notifier = booking_service()
    booking = service.create(tourist=TOURIST, provider_id=7, start_date=START, end_date=START + timedelta(days=3))
    assert booking.status == BookingStatus.REQUESTED
    assert booking.price_snapshot == Decimal('120')
    assert uow.added == [booking] and uow.commits == 1
    assert notifier.events == ['requested']


def test_booking_rules_are_enforced_by_the_service() -> None:
    service, uow, _ = booking_service(blocked={(START + timedelta(days=1)).date()})
    with pytest.raises(ApplicationError, match='unavailable'):
        service.create(tourist=TOURIST, provider_id=7, start_date=START, end_date=START + timedelta(days=3))
    guide = SimpleNamespace(id=2, role=UserRole.LOCAL_GUIDE)
    with pytest.raises(ApplicationError, match='Only traveler'):
        service.create(tourist=guide, provider_id=7, start_date=START, end_date=START + timedelta(days=1))
    # Dates in the past and very long requests are refused, as the booking form says.
    past = datetime(2027, 2, 20, tzinfo=timezone.utc)
    with pytest.raises(ApplicationError, match='from today onwards'):
        service.create(tourist=TOURIST, provider_id=7, start_date=past, end_date=past + timedelta(days=2))
    with pytest.raises(ApplicationError, match='up to 60 days'):
        service.create(tourist=TOURIST, provider_id=7, start_date=START, end_date=START + timedelta(days=61))
    # A day of slack for travelers west of UTC, and exactly 60 days is fine.
    yesterday = datetime(2027, 2, 28, tzinfo=timezone.utc)
    service, uow, _ = booking_service()
    assert service.create(tourist=TOURIST, provider_id=7, start_date=yesterday, end_date=yesterday + timedelta(days=60))
    assert uow.commits == 1


class FakeStays:
    def __init__(self, stays: list[Stay]) -> None:
        self._stays = tuple(stays)

    def all(self): return self._stays
    def areas(self): return ()
    def kind_labels(self): return {'hotel': 'Hotel', 'trek_lodge': 'Trekking lodge'}
    def notice(self): return 'test notice'


def test_stay_search_on_a_fake_catalog() -> None:
    def stay(slug, destination, kind='hotel', **extra):
        return Stay(slug=slug, name=slug.title(), kind=kind, destination=destination, area='Centre',
                    description='A test stay.', sources=(), **extra)

    service = StayService(
        stays=FakeStays([stay('lake-view', 'pokhara'), stay('high-camp', 'manang', kind='trek_lodge')]),
        destinations=StaticDestinationCatalog(),
    )
    result = service.find(query='pokhara')
    assert [item.slug for item in result.stays] == ['lake-view']
    assert result.notice == 'test notice'
    assert ('trek_lodge', 'Trekking lodge', 0) in result.kind_counts
    assert [item.slug for item in service.find(kind='trek_lodge').stays] == ['high-camp']
