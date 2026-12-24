"""Reset an existing administrator password from deployment environment values."""

import os
import sys

from app.adapters.security.password_hasher import hash_password
from app.adapters.persistence.database import SessionLocal
from app.domain.models import User, UserRole


def main() -> int:
    email = os.environ.get('ADMIN_EMAIL', '').strip().lower()
    password = os.environ.get('ADMIN_PASSWORD', '')

    if not email or not password:
        print('ADMIN_EMAIL and ADMIN_PASSWORD are required.', file=sys.stderr)
        return 2
    if len(password) < 12:
        print('ADMIN_PASSWORD must be at least 12 characters.', file=sys.stderr)
        return 2

    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == email, User.role == UserRole.ADMIN).first()
        if admin is None:
            print('Administrator not found for ADMIN_EMAIL.', file=sys.stderr)
            return 1

        admin.password_hash = hash_password(password)
        db.commit()
        print('Administrator password reset.')
        return 0
    finally:
        db.close()


if __name__ == '__main__':
    raise SystemExit(main())
