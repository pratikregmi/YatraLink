"""Create the first administrator from deployment-provided environment values.

Run after migrations with:
    ADMIN_EMAIL=... ADMIN_PASSWORD=... python -m app.commands.bootstrap_admin
"""
import os
import sys
from datetime import datetime, timezone

from app.adapters.security.password_hasher import hash_password
from app.adapters.persistence.database import SessionLocal
from app.domain.models import User, UserRole


def main() -> int:
    email = os.environ.get('ADMIN_EMAIL', '').strip().lower()
    password = os.environ.get('ADMIN_PASSWORD', '')
    full_name = os.environ.get('ADMIN_FULL_NAME', 'YatraOne Administrator').strip()

    if not email or not password:
        print('ADMIN_EMAIL and ADMIN_PASSWORD are required.', file=sys.stderr)
        return 2
    if len(password) < 12:
        print('ADMIN_PASSWORD must be at least 12 characters.', file=sys.stderr)
        return 2

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email).first()
        if existing is not None:
            if existing.role != UserRole.ADMIN:
                print('An account with ADMIN_EMAIL already exists and is not an administrator.', file=sys.stderr)
                return 1
            print('Administrator already exists; no changes made.')
            return 0

        db.add(
            User(
                full_name=full_name or 'YatraOne Administrator',
                email=email,
                password_hash=hash_password(password),
                role=UserRole.ADMIN,
                is_active=True,
                consent_at=datetime.now(timezone.utc),
                email_verified_at=datetime.now(timezone.utc),
            ),
        )
        db.commit()
        print('Administrator created.')
        return 0
    finally:
        db.close()


if __name__ == '__main__':
    raise SystemExit(main())
