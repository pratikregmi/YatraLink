import os

os.environ['DATABASE_URL'] = 'sqlite:///./test_yatraone.db'

from app.database import Base, engine
from app import models  # noqa: F401,E402

Base.metadata.create_all(bind=engine)
