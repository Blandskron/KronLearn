"""Verifica que certificates-service falle cerrado (503) en producción sin configuración KronIAM."""

import pytest
from fastapi import HTTPException


def test_certificates_production_fails_closed_without_kroniam(monkeypatch):
    from app.core.config import get_settings
    from app.core.security.jwt_utils import verify_jwt_and_get_user

    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.setenv("KRONIAM_SERVER_URL", "")
    monkeypatch.setenv("KRONIAM_API_CLIENT_ID", "")
    monkeypatch.setenv("KRONIAM_API_CLIENT_SECRET", "")
    get_settings.cache_clear()
    try:
        with pytest.raises(HTTPException) as exc:
            verify_jwt_and_get_user("opaque-token")
        assert exc.value.status_code == 503
    finally:
        get_settings.cache_clear()
