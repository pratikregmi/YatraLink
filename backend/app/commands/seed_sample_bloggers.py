"""Create sample storyteller accounts for local testing (development only).

Adds four accounts with @example.com emails, all labelled as samples: two approved,
each with one sample story, and two waiting for admin approval. Also adds a short
sample video to the Bhaktapur sample story. Existing accounts
are never changed. Refuses to run unless APP_ENV=development.

    python -m app.commands.seed_sample_bloggers
"""

import sys

from app.database import SessionLocal
from app.features.blogs.seeding import SAMPLE_PASSWORD, attach_sample_video, seed_sample_bloggers


def main() -> int:
    db = SessionLocal()
    try:
        created = seed_sample_bloggers(db)
        video_added = attach_sample_video(db)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        db.close()
    if video_added:
        print('Added the sample video to the Bhaktapur sample story.')
    if not created:
        print('Sample storytellers already exist.')
        return 0
    print('Created sample storytellers:')
    for email in created:
        print(f'  {email}')
    print(f'Password for all of them: {SAMPLE_PASSWORD}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
