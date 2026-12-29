"""Operación: formato de errores, métricas, readiness y configuración de producción."""

import pytest
from pydantic import ValidationError


def test_errors_follow_error_response_with_trace_id(client, bearer):
    r = client.patch("/api/v1/notifications/123/read", headers={**bearer("u1"), "X-Trace-ID": "trace-abc"})
    assert r.status_code == 404
    body = r.json()
    assert body["error_code"] == "not_found" and body["trace_id"] == "trace-abc"
    assert body["message"] == "Notificación no encontrada"


def test_metrics_count_sent_notifications_by_outcome(client, send):
    send("u1", idempotency_key="k-metrics")
    send("u1", idempotency_key="k-metrics")
    send("u1", "challenge_received")  # gamification no puede: forbidden
    text = client.get("/metrics").text
    assert 'kronlearn_notifications_sent_total{issuer="gamification",type="badge_awarded",outcome="created"}' in text
    assert 'kronlearn_notifications_sent_total{issuer="gamification",type="badge_awarded",outcome="duplicate"}' in text
    assert 'outcome="forbidden"' in text
    assert "u1" not in text  # nunca el usuario en las etiquetas


def test_ready_reports_503_when_the_database_fails(client, monkeypatch):
    from app.core import database

    def _down():
        raise RuntimeError("sin conexión")

    monkeypatch.setattr(database, "check_db_connection", _down)
    assert client.get("/ready").status_code == 503
    assert client.get("/health").status_code == 200


def test_production_requires_internal_api_keys(monkeypatch):
    from app.core.config import Settings

    for key in ("KRONIAM_SERVER_URL", "KRONIAM_API_CLIENT_ID", "KRONIAM_API_CLIENT_SECRET"):
        monkeypatch.delenv(key, raising=False)
    base = dict(POSTGRES_USER="u", POSTGRES_PASSWORD="p", POSTGRES_DB="d", POSTGRES_HOST="h")
    with pytest.raises(ValidationError, match="INTERNAL_API_KEYS"):
        Settings(_env_file=None, APP_ENV="production", INTERNAL_API_KEYS="", **base)
    assert Settings(_env_file=None, APP_ENV="production", INTERNAL_API_KEYS="profile:x", **base).is_production
    assert Settings(
        _env_file=None,
        APP_ENV="production",
        INTERNAL_API_KEYS="",
        KRONIAM_SERVER_URL="https://id.kronlearn.local",
        KRONIAM_API_CLIENT_ID="api",
        KRONIAM_API_CLIENT_SECRET="api-sec",
        **base,
    ).is_production
    assert not Settings(_env_file=None, APP_ENV="dev", INTERNAL_API_KEYS="", **base).is_production


def test_database_url_escapes_credentials():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        POSTGRES_USER="kron",
        POSTGRES_PASSWORD="p@ss/word",
        POSTGRES_DB="kronlearn_db",
        POSTGRES_HOST="postgres",
    )
    assert settings.database_url.password == "p@ss/word"
    assert settings.database_url.host == "postgres"


def test_production_fails_closed_with_503_without_kroniam(client, monkeypatch):
    from app.core import config

    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.setenv("KRONIAM_SERVER_URL", "")
    monkeypatch.setenv("KRONIAM_API_CLIENT_ID", "")
    monkeypatch.setenv("KRONIAM_API_CLIENT_SECRET", "")
    config.get_settings.cache_clear()
    try:
        resp = client.get("/api/v1/notifications/me", headers={"Authorization": "Bearer any-token"})
        assert resp.status_code == 503
    finally:
        config.get_settings.cache_clear()
