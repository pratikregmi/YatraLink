import os

import pytest

os.environ['DATABASE_URL'] = 'sqlite:///./verify.db'

from app.database import Base, engine
from app import models  # noqa: F401,E402


@pytest.fixture(scope='session', autouse=True)
def create_test_tables() -> None:
    Base.metadata.create_all(bind=engine)
