"""Create or refresh the YatraOne must-visit place guides.

Safe to run again: guides are matched by slug and their text is updated, while
an admin's choice to hide a guide is kept. Also adds the short Bhaktapur clip to
the Bhaktapur evening guide once an admin account exists.

    python -m app.commands.seed_blog_guides
"""

from app.adapters.persistence.database import SessionLocal
from app.features.blogs.seeding import attach_guide_video, sync_guides


def main() -> int:
    db = SessionLocal()
    try:
        created, updated = sync_guides(db)
        video_added = attach_guide_video(db)
    finally:
        db.close()
    print(f'Guides ready: {created} created, {updated} updated.')
    if video_added:
        print('Added the Bhaktapur clip to the Bhaktapur evening guide.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
