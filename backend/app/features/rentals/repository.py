"""SQLAlchemy adapters for the rentals ports."""

from datetime import date

from sqlalchemy.orm import Session, joinedload

from app.domain.models import Provider, RentalStatus, Vehicle, VehicleKind, VehicleReservation


def _with_owner(query):
    return query.options(joinedload(Vehicle.provider).joinedload(Provider.user))


class VehicleRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, vehicle_id: int) -> Vehicle | None:
        return _with_owner(self.db.query(Vehicle)).filter(Vehicle.id == vehicle_id).first()

    def list_public(self, *, destination_slug: str | None = None, kind: VehicleKind | None = None) -> list[Vehicle]:
        query = _with_owner(self.db.query(Vehicle)).filter(Vehicle.is_active.is_(True), Vehicle.hidden_by_admin.is_(False))
        if destination_slug:
            query = query.filter(Vehicle.destination_slug == destination_slug)
        if kind is not None:
            query = query.filter(Vehicle.kind == kind)
        return query.order_by(Vehicle.daily_rate, Vehicle.id).all()

    def list_for_provider(self, provider_id: int) -> list[Vehicle]:
        return self.db.query(Vehicle).filter(Vehicle.provider_id == provider_id).order_by(Vehicle.id.desc()).all()

    def list_all(self) -> list[Vehicle]:
        return _with_owner(self.db.query(Vehicle)).order_by(Vehicle.id.desc()).all()


class ReservationRepository:
    def __init__(self, db: Session):
        self.db = db

    def _query(self):
        return self.db.query(VehicleReservation).options(
            joinedload(VehicleReservation.vehicle).joinedload(Vehicle.provider).joinedload(Provider.user),
            joinedload(VehicleReservation.tourist),
        )

    def get(self, reservation_id: int) -> VehicleReservation | None:
        return self._query().filter(VehicleReservation.id == reservation_id).first()

    def list_all(self) -> list[VehicleReservation]:
        return self._query().order_by(VehicleReservation.id.desc()).all()

    def list_for_tourist(self, tourist_id: int) -> list[VehicleReservation]:
        return self._query().filter(VehicleReservation.tourist_id == tourist_id).order_by(VehicleReservation.id.desc()).all()

    def list_for_provider(self, provider_id: int) -> list[VehicleReservation]:
        return (
            self._query()
            .join(Vehicle, VehicleReservation.vehicle_id == Vehicle.id)
            .filter(Vehicle.provider_id == provider_id)
            .order_by(VehicleReservation.id.desc())
            .all()
        )

    def accepted_overlap(
        self,
        vehicle_id: int,
        first_day: date,
        last_day: date,
        *,
        exclude_reservation_id: int | None = None,
        lock_vehicle: bool = False,
    ) -> VehicleReservation | None:
        if lock_vehicle:
            # Serialises accepts for one vehicle on Postgres; SQLite ignores FOR UPDATE.
            self.db.query(Vehicle).filter(Vehicle.id == vehicle_id).with_for_update().first()
        query = self.db.query(VehicleReservation).filter(
            VehicleReservation.vehicle_id == vehicle_id,
            VehicleReservation.status == RentalStatus.ACCEPTED,
            VehicleReservation.first_day <= last_day,
            VehicleReservation.last_day >= first_day,
        )
        if exclude_reservation_id is not None:
            query = query.filter(VehicleReservation.id != exclude_reservation_id)
        return query.first()
