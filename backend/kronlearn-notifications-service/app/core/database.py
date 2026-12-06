"""Engine y sesiones SQLAlchemy creados de forma perezosa (sin conexiones al importar).

Las tablas las crea y migra ``db/`` (Alembic); este servicio nunca ejecuta DDL.
"""

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.config import get_settings

Base = declarative_base()

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(get_settings().database_url, pool_pre_ping=True, future=True)
    return _engine


def set_engine(engine: Engine) -> None:
    """Sustituye el engine (pruebas y herramientas). Reinicia la fábrica de sesiones."""
    global _engine, _session_factory
    _engine = engine
    _session_factory = None


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, future=True)
    return _session_factory


def get_db() -> Iterator[Session]:
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    with get_session_factory()() as db:
        db.execute(text("SELECT 1"))
    return True


def dispose_engine() -> None:
    if _engine is not None:
        _engine.dispose()
