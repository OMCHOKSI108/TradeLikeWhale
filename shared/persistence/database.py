"""Database connections are configured explicitly, never during module import."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False)
_engine = None


def configure(url=None):
    global _engine
    url = url or os.environ["DATABASE_URL"]
    options = {"check_same_thread": False} if url.startswith("sqlite:") else {}
    if _engine is not None:
        _engine.dispose()
    _engine = create_engine(url, connect_args=options, pool_pre_ping=True)
    SessionLocal.configure(bind=_engine)
    return _engine


def init_db():
    # Schema changes are owned by the migration service, not request handlers.
    if _engine is None:
        raise RuntimeError("Database has not been configured")


def get_db():
    with SessionLocal() as session:
        yield session
