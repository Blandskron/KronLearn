"""Fixtures comunes: una app por sesión de pruebas, SQLite en memoria vaciada antes de cada prueba y JWT
RS256 firmados con una clave de prueba. La configuración se lee en cada petición (``get_settings``)."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete
from sqlalchemy.pool import StaticPool

from app.tests.support import GAMIFICATION_KEY, INTERNAL_API_KEYS, LEGACY_IA_TOKEN


@pytest.fixture(scope="session")
def rsa_private_pem(tmp_path_factory):
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    pem_file = tmp_path_factory.mktemp("keys") / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    env = pytest.MonkeyPatch()
    env.setenv("APP_ENV", "dev")
    env.setenv("POSTGRES_USER", "test")
    env.setenv("POSTGRES_PASSWORD", "test")
    env.setenv("POSTGRES_DB", "test")
    env.setenv("POSTGRES_HOST", "localhost")
    env.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    env.setenv("INTERNAL_API_KEYS", INTERNAL_API_KEYS)
    env.setenv("IA_CHALLENGES_TOKEN", LEGACY_IA_TOKEN)
    env.setenv("METRICS_TOKEN", "")
    yield priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    env.undo()


@pytest.fixture(scope="session")
def app_and_engine(rsa_private_pem):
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
def bearer(rsa_private_pem):
    """Cabecera Authorization con un JWT de acceso válido para ``sub``."""

    def _make(sub: str) -> dict[str, str]:
        token = jwt.encode(
            {"sub": sub, "exp": datetime.now(timezone.utc) + timedelta(minutes=10)},
            rsa_private_pem,
            algorithm="RS256",
        )
        return {"Authorization": f"Bearer {token}"}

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
