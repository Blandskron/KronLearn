"""Fixtures compartidas: app sobre SQLite en memoria, claves RSA efímeras y estado limpio por prueba."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

INTERNAL_KEY = "valid-secret-key"
LEVELS_KEY = "levels:levels-secret"
TEST_SALT = "test-salt"

_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PRIVATE_PEM = _private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
).decode("utf-8")
PUBLIC_PEM = (
    _private_key.public_key()
    .public_bytes(encoding=serialization.Encoding.PEM, format=serialization.PublicFormat.SubjectPublicKeyInfo)
    .decode("utf-8")
)


def make_token(sub: str, groups: tuple[str, ...] = ("user",), **claims) -> str:
    payload = {"sub": sub, "groups": list(groups), "exp": datetime.now(timezone.utc) + timedelta(minutes=5), **claims}
    return jwt.encode(payload, PRIVATE_PEM, algorithm="RS256")


def bearer(sub: str, groups: tuple[str, ...] = ("user",)) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token(sub, groups)}"}


INTERNAL_HEADERS = {"X-API-KEY": INTERNAL_KEY}


@pytest.fixture(scope="session")
def app_and_engine(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    mp.setenv("POSTGRES_USER", "test")
    mp.setenv("POSTGRES_PASSWORD", "test")
    mp.setenv("INTERNAL_API_KEYS", f"{INTERNAL_KEY},{LEVELS_KEY}")
    mp.setenv("PII_PSEUDONYM_SALT", TEST_SALT)
    # Sin tope diario por defecto: varias pruebas cruzan rangos con otorgamientos grandes.
    # test_privacy_and_abuse.py lo activa explícitamente donde lo verifica.
    mp.setenv("POINTS_DAILY_CAP_PER_ISSUER", "0")
    mp.setenv("CORS_ALLOW_ORIGINS", "http://localhost:4200")
    mp.delenv("APP_ENV", raising=False)
    mp.setenv("ENV", "dev")

    from app.core.config import get_settings

    get_settings.cache_clear()
    # Archivo SQLite (no :memory:) para que el dispose del lifespan entre clientes no borre el esquema.
    db_file = tmp_path_factory.mktemp("gamification") / "test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    from app.db.session import set_engine

    set_engine(engine)
    from app.main import app
    from app.models.base_model import Base

    Base.metadata.create_all(bind=engine)
    with patch("kronlearn_shared.security.jwt.load_public_key_cached", return_value=PUBLIC_PEM):
        yield app, engine
    mp.undo()


@pytest.fixture
def client(app_and_engine):
    app, _ = app_and_engine
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def _clean_state(app_and_engine):
    """Cada prueba parte con tablas vacías."""
    _, engine = app_and_engine
    from app.models.base_model import Base

    from app.services.points_service import _RankingCache

    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
    _RankingCache.clear()
    from app.api.v1.routes import user_read_limiter, user_write_limiter

    user_read_limiter.reset()
    user_write_limiter.reset()
    yield


@pytest.fixture(autouse=True)
def sent_notifications(monkeypatch):
    """Captura las notificaciones en lugar de llamar a notifications-service."""
    sent: list = []

    async def _capture(notifications):
        sent.extend(notifications)

    from app.services.notifier import Notifier

    monkeypatch.setattr(Notifier, "send_all", _capture)
    return sent


class FakeClock:
    """Reloj controlable para simular cambios de día (ver app.services.streak_service.utc_now)."""

    def __init__(self, start: datetime):
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta) -> None:
        self.now = self.now + timedelta(**delta)


@pytest.fixture
def clock(monkeypatch):
    fake = FakeClock(datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc))
    monkeypatch.setattr("app.services.streak_service.utc_now", fake)
    return fake


def ledger_rows(engine, user_ref: str) -> list:
    from sqlalchemy import text

    with engine.connect() as conn:
        return list(
            conn.execute(
                text(
                    "SELECT delta_requested, delta_applied, balance_after, source, issuer_service, actor_ref, "
                    "idempotency_key, reason FROM points_transactions WHERE user_ref = :u ORDER BY created_at, id"
                ),
                {"u": user_ref},
            )
        )
