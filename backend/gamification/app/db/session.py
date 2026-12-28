"""Engine y sesiones SQLAlchemy creados de forma perezosa (sin efectos al importar)."""

from collections.abc import Iterator

from sqlalchemy import URL, Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def build_database_url(settings: Settings) -> URL:
    """Construye la URL escapando credenciales (una contraseña con '@' o '/' no rompe la conexión)."""
    return URL.create(
        drivername="postgresql+psycopg",
        username=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        host=settings.POSTGRES_HOST,
        port=int(settings.POSTGRES_PORT),
        database=settings.POSTGRES_DB,
    )


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(build_database_url(get_settings()), pool_pre_ping=True, future=True)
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
