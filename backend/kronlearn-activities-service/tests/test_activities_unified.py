"""Tests unitarios, de integración y E2E para KRONLEARN-ACTIVITIES-SERVICE."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _make_rsa_and_token(user_ref: str = "user-99", username: str = "Ada Lovelace") -> tuple[str, str]:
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
    token = jwt.encode(
        {
            "sub": user_ref,
            "username": username,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        },
        priv_pem,
        algorithm="RS256",
    )
    return pub_pem, token


def _build_test_app(tmp_path, monkeypatch):
    pub_pem, token = _make_rsa_and_token()
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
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
    import app.models.activity  # noqa: F401

    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    return app, token


def test_activities_glossary_and_e2e_flow(tmp_path, monkeypatch):
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}", "X-Trace-ID": "trace-act-1"}

    with TestClient(app) as client:
        # 1. Health & Ready
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # 2. Auth requerido
        assert client.get("/api/v1/activities/progress-summary").status_code == 401

        # 3. Crear actividad y consultar detalle
        r_act = client.post(
            "/api/v1/activities/",
            headers=headers,
            json={
                "level_id": "lvl-1",
                "course_id": "course-python",
                "topic": "Python Asíncrono",
                "title": "Laboratorio asyncio.gather",
                "kind": "practice",
                "instructions": "Ejecuta 3 tareas concurrentes",
                "estimated_minutes": 20,
            },
        )
        assert r_act.status_code == 201
        act_id = r_act.json()["id"]
        assert client.get(f"/api/v1/activities/{act_id}", headers=headers).status_code == 200

        # 4. Registrar progreso granular (upsert)
        r_prog1 = client.post(
            f"/api/v1/activities/{act_id}/progress",
            headers=headers,
            json={"progress_ratio": 50.0, "artifacts": {"repo": "url"}, "notes": "En curso"},
        )
        assert r_prog1.status_code == 200
        assert r_prog1.json()["progress_ratio"] == 50.0

        r_prog2 = client.post(
            f"/api/v1/activities/{act_id}/progress",
            headers=headers,
            json={"progress_ratio": 100.0, "artifacts": {"repo": "url"}, "notes": "Completado"},
        )
        assert r_prog2.status_code == 200
        assert r_prog2.json()["progress_ratio"] == 100.0

        # 5. Glosario universal + alias /glosario por compatibilidad frontend
        r_term = client.post(
            "/api/v1/glossary/",
            headers=headers,
            json={
                "topic": "Python Asíncrono",
                "term": "Corrutina",
                "definition": "Función definida con async def que puede pausarse con await.",
            },
        )
        assert r_term.status_code == 201
        r_tree = client.get("/api/v1/glosario/tree", headers=headers)
        assert r_tree.status_code == 200
        assert r_tree.json()[0]["competencia"] == "Python Asíncrono"
        assert client.get("/api/v1/glossary/Inexistente", headers=headers).status_code == 404

        # 6. Resumen consolidado y emisión de certificado sin hardcoding ("Tity")
        with (
            patch("app.services.clients.ServiceClients.get_profile", new=AsyncMock(return_value={"full_name": "Ada Lovelace", "target_topic": "Python Asíncrono"})),
            patch("app.services.clients.ServiceClients.get_points", new=AsyncMock(return_value=6500)),
            patch("app.services.clients.ServiceClients.get_levels", new=AsyncMock(return_value=[{"course_id": "c1", "levels": [{"status": "completed"}]}])),
            patch("app.services.clients.ServiceClients.get_user_certificates", new=AsyncMock(return_value=[])),
            patch("app.services.clients.ServiceClients.issue_certificate", new=AsyncMock(return_value={"certificate_code": "CERT-2026-ABC123"})) as mock_issue,
        ):
            r_summary = client.get("/api/v1/activities/progress-summary", headers=headers)
            assert r_summary.status_code == 200
            assert r_summary.json()["learning_topic"] == "Python Asíncrono"
            assert r_summary.json()["modules_completed"] == 1
            assert r_summary.json()["tier_name"] == "Practicante"

            r_ach = client.get("/api/v1/activities/achievements", headers=headers)
            assert r_ach.status_code == 200
            assert r_ach.json()["achievements"][0]["unlocked"] is True

            r_issue = client.post("/api/v1/activities/achievements/1/issue", headers=headers)
            assert r_issue.status_code == 200
            assert r_issue.json()["success"] is True
            assert r_issue.json()["certificate_code"] == "CERT-2026-ABC123"
            assert mock_issue.call_args.args[1]["student_name"] == "Ada Lovelace"
