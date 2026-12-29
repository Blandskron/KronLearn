"""Configuración: secretos obligatorios en producción (H07)."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

BASE = {"POSTGRES_USER": "u", "POSTGRES_PASSWORD": "p"}


def _settings(monkeypatch, **env):
    for key in ("APP_ENV", "ENV", "INTERNAL_API_KEYS", "PII_PSEUDONYM_SALT"):
        monkeypatch.delenv(key, raising=False)
    for key, value in {**BASE, **env}.items():
        monkeypatch.setenv(key, value)
    return Settings(_env_file=None)


def test_dev_allows_missing_secrets(monkeypatch):
    s = _settings(monkeypatch, ENV="dev")
    assert s.internal_api_keys == []


@pytest.mark.parametrize("env_var", ["ENV", "APP_ENV"])
def test_production_requires_internal_keys_and_salt(monkeypatch, env_var):
    with pytest.raises(ValidationError) as exc:
        _settings(monkeypatch, **{env_var: "production"})
    assert "INTERNAL_API_KEYS" in str(exc.value)
    assert "PII_PSEUDONYM_SALT" in str(exc.value)


def test_production_starts_with_secrets(monkeypatch):
    s = _settings(monkeypatch, ENV="prod", INTERNAL_API_KEYS=" a , b ,", PII_PSEUDONYM_SALT="salt")
    assert s.is_production
    assert s.internal_api_keys == ["a", "b"]


def test_production_starts_with_kroniam_service_account_without_internal_keys(monkeypatch):
    s = _settings(
        monkeypatch,
        ENV="prod",
        KRONIAM_SERVER_URL="https://id.kronlearn.local",
        KRONIAM_API_CLIENT_ID="api",
        KRONIAM_API_CLIENT_SECRET="api-sec",
        KRONIAM_SERVICE_CLIENT_ID="svc-gamification",
        KRONIAM_SERVICE_CLIENT_SECRET="svc-sec",
        PII_PSEUDONYM_SALT="salt",
    )
    assert s.is_production
    assert s.has_kroniam_service_auth
    assert s.internal_api_keys == []
