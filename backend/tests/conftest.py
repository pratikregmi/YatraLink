import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

# Each test session gets its own throwaway SQLite file. This must be set before
# any `app` module is imported, because settings and the engine are created at
# import time. Never point tests at a development database.
_TEST_DB_DIR = tempfile.TemporaryDirectory(prefix='yatraone-tests-')
os.environ['DATABASE_URL'] = f'sqlite:///{Path(_TEST_DB_DIR.name) / "test.db"}'
# Emails go to an in-memory outbox, never a real inbox. Verification is off by default
# so older tests can log in right after signup; tests that need it switch it on.
os.environ['MAIL_BACKEND'] = 'memory'
os.environ['EMAIL_VERIFICATION_REQUIRED'] = 'false'
os.environ['FRONTEND_URL'] = 'http://frontend.local'
# Blog uploads go to a throwaway folder, never the development uploads folder.
_TEST_MEDIA_DIR = tempfile.TemporaryDirectory(prefix='yatraone-test-media-')
os.environ['MEDIA_ROOT'] = _TEST_MEDIA_DIR.name

from app.adapters.persistence.database import engine  # noqa: E402
from app.domain.models import Base  # noqa: E402


@pytest.fixture(scope='session', autouse=True)
def create_test_tables() -> Iterator[None]:
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()
    _TEST_DB_DIR.cleanup()
    _TEST_MEDIA_DIR.cleanup()
