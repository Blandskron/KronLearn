from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from app.core.config import get_settings

_settings = get_settings()
_engine = create_engine(_settings.DATABASE_URL, pool_pre_ping=True, future=True)
_SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False, future=True)

def get_db() -> Session:
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()
