"""Create storyteller accounts for testing admin approval locally (development only).

Adds four accounts with @example.com emails: two approved and two waiting for admin
approval. They publish nothing. Existing accounts are never changed. Refuses to run
unless APP_ENV=development.

    python -m app.commands.seed_sample_bloggers
"""

import sys

from app.adapters.persistence.database import SessionLocal
from app.features.blogs.seeding import SAMPLE_PASSWORD, seed_sample_bloggers


def main() -> int:
    db = SessionLocal()
    try:
        created = seed_sample_bloggers(db)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        db.close()
    if not created:
        print('Test storyteller accounts already exist.')
        return 0
    print('Created test storyteller accounts:')
    for email in created:
        print(f'  {email}')
    print(f'Password for all of them: {SAMPLE_PASSWORD}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
