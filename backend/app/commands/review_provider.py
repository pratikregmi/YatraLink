"""Set a provider profile's review status from the command line.

Approval makes a guide visible to travelers. It does not mark anyone as verified:
trust labels come only from approved verification records.

    python -m app.commands.review_provider list
    python -m app.commands.review_provider approve guide@example.com
    python -m app.commands.review_provider reject guide@example.com
"""

import sys

from app.adapters.persistence.database import SessionLocal
from app.features.providers.service import PLACEHOLDER_BIO
from app.domain.models import Provider, ProviderStatus, User

ACTIONS = {
    'approve': ProviderStatus.APPROVED,
    'reject': ProviderStatus.REJECTED,
    'suspend': ProviderStatus.SUSPENDED,
    'pending': ProviderStatus.PENDING,
}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in {'list', *ACTIONS}:
        print(__doc__.strip(), file=sys.stderr)
        return 2

    db = SessionLocal()
    try:
        if argv[0] == 'list':
            rows = db.query(Provider, User).join(User, Provider.user_id == User.id).order_by(Provider.id).all()
            if not rows:
                print('No provider profiles yet.')
            for provider, user in rows:
                complete = 'profile complete' if provider.bio != PLACEHOLDER_BIO else 'profile NOT completed'
                areas = ', '.join(provider.destinations) or 'no destinations'
                print(f'#{provider.id} {user.email} [{provider.status.value}] {provider.category.value}; {complete}; {areas}')
            return 0

        if len(argv) != 2:
            print('Give the guide account email.', file=sys.stderr)
            return 2
        email = argv[1].strip().lower()
        row = db.query(Provider, User).join(User, Provider.user_id == User.id).filter(User.email == email).first()
        if row is None:
            print(f'No provider profile for {email}.', file=sys.stderr)
            return 1
        provider, _ = row
        status = ACTIONS[argv[0]]
        if status == ProviderStatus.APPROVED and provider.bio == PLACEHOLDER_BIO:
            print('This guide has not completed onboarding yet; nothing changed.', file=sys.stderr)
            return 1
        provider.status = status
        db.commit()
        print(f'Provider #{provider.id} ({email}) is now {status.value}.')
        return 0
    finally:
        db.close()


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
