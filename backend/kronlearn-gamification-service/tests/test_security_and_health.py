"""Tests de seguridad (/points/add-internal) y observabilidad (/health) para Gamification."""

from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool


def test_gamification_health_and_api_key_validation(monkeypatch):
    monkeypatch.setenv("POSTGRES_USER", "test")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test")
    monkeypatch.setenv("INTERNAL_API_KEYS", "valid-secret-key")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "http://localhost:4200")

    from app.core.config import get_settings

    get_settings.cache_clear()
    sqlite_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    with patch("sqlalchemy.create_engine", return_value=sqlite_engine):
        from app.main import app
        from app.models.base_model import Base

        Base.metadata.create_all(bind=sqlite_engine)

        with TestClient(app) as client:
            r_health = client.get("/health")
            assert r_health.status_code == 200
            assert r_health.json()["status"] == "ok"

            # Sin X-API-KEY -> 401
            r_no_key = client.post(
                "/api/v1/gamification/points/add-internal",
                json={"user_ref": "u1", "points": 50, "reason": "test"},
            )
            assert r_no_key.status_code == 401

            # X-API-KEY arbitraria -> 403
            r_bad_key = client.post(
                "/api/v1/gamification/points/add-internal",
                json={"user_ref": "u1", "points": 50, "reason": "test"},
                headers={"X-API-KEY": "arbitrary-non-empty-string"},
            )
            assert r_bad_key.status_code == 403

            # X-API-KEY válida -> 200 (con idempotencia y límite no negativo)
            r_ok = client.post(
                "/api/v1/gamification/points/add-internal",
                json={"user_ref": "u1", "points": 50, "reason": "test", "idempotency_key": "k1"},
                headers={"X-API-KEY": "valid-secret-key"},
            )
            assert r_ok.status_code == 200
            assert r_ok.json()["total_points"] == 50

            # Reintento con misma idempotency_key no duplica puntos
            r_dup = client.post(
                "/api/v1/gamification/points/add-internal",
                json={"user_ref": "u1", "points": 50, "reason": "test", "idempotency_key": "k1"},
                headers={"X-API-KEY": "valid-secret-key"},
            )
            assert r_dup.status_code == 200
            assert r_dup.json()["total_points"] == 50

            # Puntos excesivos rechazados (422)
            r_over = client.post(
                "/api/v1/gamification/points/add-internal",
                json={"user_ref": "u1", "points": 999999, "reason": "hack"},
                headers={"X-API-KEY": "valid-secret-key"},
            )
            assert r_over.status_code == 422

            # Saldo nunca baja de 0
            r_neg = client.post(
                "/api/v1/gamification/points/add-internal",
                json={"user_ref": "u1", "points": -500, "reason": "penalty"},
                headers={"X-API-KEY": "valid-secret-key"},
            )
            assert r_neg.status_code == 200
            assert r_neg.json()["total_points"] == 0

            # Ranking y restricción de /points/add para usuario no admin
            from datetime import datetime, timedelta, timezone
            import jwt
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric import rsa

            priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            priv_pem = priv.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            ).decode("utf-8")
            pub_pem = priv.public_key().public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            ).decode("utf-8")

            user_tok = jwt.encode(
                {"sub": "u1", "groups": ["user"], "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
                priv_pem,
                algorithm="RS256",
            )
            with patch("kronlearn_shared.security.jwt.load_public_key_cached", return_value=pub_pem):
                assert (
                    client.post(
                        "/api/v1/gamification/points/add",
                        json={"points": 999999},
                        headers={"Authorization": f"Bearer {user_tok}"},
                    ).status_code
                    == 403
                )
                r_rank = client.get("/api/v1/gamification/ranking", headers={"Authorization": f"Bearer {user_tok}"})
                assert r_rank.status_code == 200
                assert r_rank.json()[0]["user_ref"] == "u1"

                r_streak = client.post(
                    "/api/v1/gamification/streak/checkin",
                    json={"minutes_studied": 25, "daily_goal_minutes": 20},
                    headers={"Authorization": f"Bearer {user_tok}"},
                )
                assert r_streak.status_code == 200
                assert r_streak.json()["current_streak"] == 1
                assert r_streak.json()["minutes_today"] == 25
