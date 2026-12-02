"""Tests unitarios y de integración para KRONLEARN-CHALLENGES-SERVICE."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _make_rsa_and_tokens():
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
    t1 = jwt.encode({"sub": "u1", "exp": datetime.now(timezone.utc) + timedelta(minutes=10)}, priv_pem, algorithm="RS256")
    t2 = jwt.encode({"sub": "u2", "exp": datetime.now(timezone.utc) + timedelta(minutes=10)}, priv_pem, algorithm="RS256")
    t3 = jwt.encode({"sub": "u3", "exp": datetime.now(timezone.utc) + timedelta(minutes=10)}, priv_pem, algorithm="RS256")
    return pub_pem, t1, t2, t3


def test_challenges_auth_send_and_status_lifecycle(tmp_path, monkeypatch):
    pub_pem, t1, t2, t3 = _make_rsa_and_tokens()
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    monkeypatch.setenv("IA_CHALLENGES_TOKEN", "ch-secret")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "http://localhost:4200")

    from app.core.config import get_settings

    get_settings.cache_clear()

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    import app.db.session as session_mod
    import app.models.challenge  # noqa: F401

    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # Enviar reto (POST /send reparado) con notificación X-API-KEY
        mock_notif = MagicMock(status_code=201)
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_notif)) as mock_post:
            r_send = client.post(
                "/api/v1/challenges/send",
                headers={"Authorization": f"Bearer {t1}"},
                json={"challenged_ref": "u2", "topic": "Finanzas Personales", "message": "¿Aceptas el reto?"},
            )
            assert r_send.status_code == 201
            ch_id = r_send.json()["id"]
            assert mock_post.call_args.kwargs["headers"]["X-API-KEY"] == "ch-secret"
            assert mock_post.call_args.kwargs["json"]["type"] == "challenge_received"

        # PATCH /{id}/status requiere JWT y prohíbe terceros
        assert client.patch(f"/api/v1/challenges/{ch_id}/status", json={"status": "accepted"}).status_code == 401
        assert (
            client.patch(
                f"/api/v1/challenges/{ch_id}/status",
                headers={"Authorization": f"Bearer {t3}"},
                json={"status": "accepted"},
            ).status_code
            == 403
        )
        r_acc = client.patch(
            f"/api/v1/challenges/{ch_id}/status",
            headers={"Authorization": f"Bearer {t2}"},
            json={"status": "accepted"},
        )
        assert r_acc.status_code == 200
        assert r_acc.json()["status"] == "accepted"

        # Listar /me
        assert len(client.get("/api/v1/challenges/me", headers={"Authorization": f"Bearer {t2}"}).json()) == 1

        # Duelo 1v1 verificado y liga semanal anonimizada
        s1 = client.post(
            f"/api/v1/challenges/{ch_id}/submit-score",
            headers={"Authorization": f"Bearer {t1}"},
            json={"correct_answers": 4, "total_questions": 5},
        )
        assert s1.status_code == 200
        s2 = client.post(
            f"/api/v1/challenges/{ch_id}/submit-score",
            headers={"Authorization": f"Bearer {t2}"},
            json={"correct_answers": 5, "total_questions": 5},
        )
        assert s2.status_code == 200
        assert s2.json()["status"] == "completed"
        assert s2.json()["winner_handle"].startswith("anon:")

        league = client.get("/api/v1/challenges/leagues/weekly", headers={"Authorization": f"Bearer {t1}"})
        assert league.status_code == 200
        assert len(league.json()) == 2
        assert league.json()[0]["handle"].startswith("anon:")
