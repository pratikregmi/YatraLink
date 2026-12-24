"""User persistence operations."""

from sqlalchemy.orm import Session

from app.domain.models import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        return self.db.query(User).filter(User.email == email.strip().lower()).first()

    def get_by_id(self, user_id: int, active_only: bool = False) -> User | None:
        query = self.db.query(User).filter(User.id == user_id)
        if active_only:
            query = query.filter(User.is_active.is_(True))
        return query.first()

    def list_all(self) -> list[User]:
        return self.db.query(User).order_by(User.id).all()

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user
