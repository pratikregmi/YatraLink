"""SQLAlchemy adapter for the UnitOfWork port."""

from typing import Any

from sqlalchemy.orm import Session


class SqlAlchemyUnitOfWork:
    def __init__(self, session: Session):
        self.session = session

    def add(self, entity: Any) -> None:
        self.session.add(entity)

    def delete(self, entity: Any) -> None:
        self.session.delete(entity)

    def flush(self) -> None:
        self.session.flush()

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()

    def refresh(self, entity: Any) -> None:
        self.session.refresh(entity)

    def expire_all(self) -> None:
        self.session.expire_all()
