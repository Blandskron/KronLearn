"""Tests unitarios y de integración para KRONLEARN-NOTIFICATIONS-SERVICE."""

from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def test_notifications_send_list_read_and_health(tmp_path, monkeypatch):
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
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("POSTGRES_USER", "test")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test")
    monkeypatch.setenv("POSTGRES_DB", "test")
    monkeypatch.setenv("POSTGRES_HOST", "localhost")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    monkeypatch.setenv("IA_CHALLENGES_TOKEN", "challenges-secret")
    monkeypatch.setenv("INTERNAL_API_KEYS", "profile:notif-secret")

    from app.core import config as cfg_mod

    cfg_mod.get_settings.cache_clear()
    cfg_mod.settings = cfg_mod.get_settings()

    from unittest.mock import patch

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with patch("sqlalchemy.create_engine", return_value=engine):
        import app.core.database as db_mod
        import app.utils.common as common_mod
        from app.models.notification import Notification  # noqa: F401

        db_mod.SessionLocal = TestingSessionLocal
        common_mod.SessionLocal = TestingSessionLocal
        db_mod.Base.metadata.create_all(bind=engine)

        from app.main import app

    token = jwt.encode(
        {"sub": "user-44", "exp": datetime.now(timezone.utc) + timedelta(minutes=10)},
        priv_pem,
        algorithm="RS256",
    )

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        # X-API-KEY inválida -> 403
        assert (
            client.post(
                "/api/v1/notifications/send",
                headers={"X-API-KEY": "wrong-key"},
                json={"user_ref": "user-44", "type": "challenge_sent", "payload": {"msg": "test"}},
            ).status_code
            == 403
        )

        # Envío válido con nuevo tipo challenge_sent / course_designed
        r_send = client.post(
            "/api/v1/notifications/send",
            headers={"X-API-KEY": "challenges-secret"},
            json={"user_ref": "user-44", "type": "course_designed", "payload": {"course": "Rust"}},
        )
        assert r_send.status_code == 201
        notif_id = r_send.json()["id"]

        # Listar y marcar como leída
        r_me = client.get("/api/v1/notifications/me", headers={"Authorization": f"Bearer {token}"})
        assert r_me.status_code == 200
        assert r_me.json()["total"] == 1

        r_read = client.patch(
            f"/api/v1/notifications/{notif_id}/read",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r_read.status_code == 200
        assert r_read.json()["success"] is True

        r_latest = client.get("/api/v1/notifications/me/latest", headers={"Authorization": f"Bearer {token}"})
        assert r_latest.status_code == 200

        # Tipos emitidos por gamification-service (Ciclo 2): insignia de rango y racha perdida
        for notif_type, payload in (
            ("badge_awarded", {"message": "¡Alcanzaste el rango Practicante!", "badge_code": "BADGE-TIER-2-PRACTICANTE"}),
            ("streak_lost", {"message": "Tu racha de 5 días terminó.", "previous_streak": 5}),
        ):
            r_gamification = client.post(
                "/api/v1/notifications/send",
                headers={"X-API-KEY": "challenges-secret"},
                json={"user_ref": "user-44", "type": notif_type, "payload": payload},
            )
            assert r_gamification.status_code == 201, r_gamification.text
            assert r_gamification.json()["type"] == notif_type

        # ARCO: profile exporta y suprime los avisos del usuario; el token IA_* heredado no sirve aquí
        privacy = "/api/v1/notifications/internal/privacy"
        internal = {"X-API-KEY": "profile:notif-secret"}
        assert client.get(f"{privacy}/export/user-44", headers={"X-API-KEY": "challenges-secret"}).status_code == 403
        exported = client.get(f"{privacy}/export/user-44", headers=internal).json()
        assert exported["service"] == "notifications"
        assert {n["type"] for n in exported["notifications"]} == {"course_designed", "badge_awarded", "streak_lost"}
        erased = client.delete(f"{privacy}/erasure/user-44", headers=internal).json()
        assert erased == {"service": "notifications", "deleted": {"notifications": 3}}
        me = client.get("/api/v1/notifications/me", headers={"Authorization": f"Bearer {token}"}).json()
        assert me["total"] == 0
