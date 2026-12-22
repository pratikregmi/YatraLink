"""Create or refresh the YatraLink must-visit place guides.

Safe to run again: guides are matched by slug and their text is updated, while
an admin's choice to hide a guide is kept.

    python -m app.commands.seed_blog_guides
"""

from app.database import SessionLocal
from app.features.blogs.seeding import sync_guides


def main() -> int:
    db = SessionLocal()
    try:
        created, updated = sync_guides(db)
    finally:
        db.close()
    print(f'Guides ready: {created} created, {updated} updated.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
