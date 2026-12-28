"""Fixtures comunes: una app por sesión de pruebas, SQLite en memoria vaciada antes de cada prueba e
introspección KronIAM RFC 7662 simulada en memoria. La configuración se lee en cada petición (``get_settings``)."""

import pytest
from fastapi.testclient import TestClient
from kronlearn_shared.security import KronIAMMock
from sqlalchemy import create_engine, delete
from sqlalchemy.pool import StaticPool

from app.tests.support import GAMIFICATION_KEY, INTERNAL_API_KEYS, LEGACY_IA_TOKEN


@pytest.fixture(scope="session")
def kroniam_mock():
    kroniam = KronIAMMock()
    env = pytest.MonkeyPatch()
    env.setenv("APP_ENV", "dev")
    env.setenv("POSTGRES_USER", "test")
    env.setenv("POSTGRES_PASSWORD", "test")
    env.setenv("POSTGRES_DB", "test")
    env.setenv("POSTGRES_HOST", "localhost")
    env.setenv("INTERNAL_API_KEYS", INTERNAL_API_KEYS)
    env.setenv("IA_CHALLENGES_TOKEN", LEGACY_IA_TOKEN)
    env.setenv("METRICS_TOKEN", "")
    for k, v in kroniam.env_vars().items():
        env.setenv(k, v)
    with kroniam:
        yield kroniam
    env.undo()


@pytest.fixture(scope="session")
def app_and_engine(kroniam_mock):
    from app.core import config, database

    config.get_settings.cache_clear()
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    database.set_engine(engine)

    from app.models.notification import Notification  # noqa: F401  (registra la tabla en Base)

    database.Base.metadata.create_all(bind=engine)

    from app.main import app

    return app, engine


@pytest.fixture
def sessions(app_and_engine):
    from app.core import config, database
    from app.models.notification import Notification

    config.get_settings.cache_clear()
    engine = app_and_engine[1]
    database.set_engine(engine)
    # El lifespan de TestClient libera el engine al cerrar: con StaticPool la BD en memoria se recrea vacía.
    database.Base.metadata.create_all(bind=engine)
    factory = database.get_session_factory()
    with factory() as db:
        db.execute(delete(Notification))
        db.commit()
    yield factory
    config.get_settings.cache_clear()


@pytest.fixture
def client(app_and_engine, sessions):
    app, _ = app_and_engine
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def bearer(kroniam_mock):
    """Cabecera Authorization con un token opaco activo en el mock KronIAM para ``sub``."""

    def _make(sub: str) -> dict[str, str]:
        return kroniam_mock.bearer_headers(kroniam_mock.issue_token(sub))

    return _make


@pytest.fixture
def send(client):
    """Envía un aviso (por defecto con la clave de gamification) y devuelve la respuesta."""

    def _send(
        user_ref: str,
        notif_type: str = "badge_awarded",
        payload: dict | None = None,
        key: str = GAMIFICATION_KEY,
        idempotency_key: str | None = None,
    ):
        body = {"user_ref": user_ref, "type": notif_type, "payload": payload or {"message": "Aviso de prueba"}}
        if idempotency_key is not None:
            body["idempotency_key"] = idempotency_key
        return client.post("/api/v1/notifications/send", headers={"X-API-KEY": key}, json=body)

    return _send
