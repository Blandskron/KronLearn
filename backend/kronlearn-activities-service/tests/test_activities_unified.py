"""Tests unitarios, de seguridad, contratos e integración para KRONLEARN-ACTIVITIES-SERVICE."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from kronlearn_shared.http import ServiceResult
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _make_rsa_keypair() -> tuple[str, str]:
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
    return priv_pem, pub_pem


def _sign_token(
    priv_pem: str,
    user_ref: str = "user-99",
    username: str = "Ada Lovelace",
    scopes: list[str] | None = None,
) -> str:
    payload = {
        "sub": user_ref,
        "username": username,
        "scopes": scopes or ["student"],
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
    }
    return jwt.encode(payload, priv_pem, algorithm="RS256")


def _build_test_app(tmp_path, monkeypatch):
    priv_pem, pub_pem = _make_rsa_keypair()
    student_token = _sign_token(priv_pem, scopes=["student"])
    admin_token = _sign_token(priv_pem, user_ref="admin-1", username="Admin", scopes=["admin"])
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "http://localhost:4200")
    monkeypatch.setenv("INTERNAL_API_KEYS", "internal-activities-secret")

    from app.core.config import get_settings
    from kronlearn_shared.security import load_public_key_cached

    get_settings.cache_clear()
    load_public_key_cached.cache_clear()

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

    return app, student_token, admin_token


def test_activities_rbac_contracts_progress_glossary_and_badges(tmp_path, monkeypatch):
    app, student_token, admin_token = _build_test_app(tmp_path, monkeypatch)
    student_headers = {"Authorization": f"Bearer {student_token}", "X-Trace-ID": "trace-act-1"}
    admin_headers = {"Authorization": f"Bearer {admin_token}", "X-Trace-ID": "trace-act-admin"}
    internal_headers = {"X-API-KEY": "internal-activities-secret", "X-Trace-ID": "trace-act-int"}

    with TestClient(app) as client:
        # 1. Health & Ready
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # 2. Auth requerido (401)
        assert client.get("/api/v1/activities/progress-summary").status_code == 401
        assert client.post("/api/v1/activities/", json={"level_id": "lvl-1", "title": "X"}).status_code == 401

        # 3. RBAC: estudiante no puede crear actividades ni contaminar glosario global (403)
        activity_payload = {
            "level_id": "lvl-1",
            "course_id": "course-python",
            "topic": "Python Asíncrono",
            "title": "Laboratorio asyncio.gather",
            "kind": "practice",
            "instructions": "Ejecuta 3 tareas concurrentes",
            "estimated_minutes": 20,
            "metadata": {"difficulty": "intermediate"},
        }
        assert client.post("/api/v1/activities/", headers=student_headers, json=activity_payload).status_code == 403
        assert (
            client.post(
                "/api/v1/glossary/",
                headers=student_headers,
                json={"topic": "Python", "term": "Spam", "definition": "No permitido"},
            ).status_code
            == 403
        )

        # 4. Servicio interno (X-API-KEY) crea actividad y ActivityOut serializa "metadata" (no extra_metadata)
        r_act = client.post("/api/v1/activities/", headers=internal_headers, json=activity_payload)
        assert r_act.status_code == 201
        act_body = r_act.json()
        assert act_body["metadata"] == {"difficulty": "intermediate"}
        assert "extra_metadata" not in act_body
        act_id = act_body["id"]

        r_detail = client.get(f"/api/v1/activities/{act_id}", headers=student_headers)
        assert r_detail.status_code == 200
        assert r_detail.json()["metadata"] == {"difficulty": "intermediate"}

        # 5. Progreso granular (upsert idempotente + alias progress_percentage + límites de payload)
        r_prog1 = client.post(
            f"/api/v1/activities/{act_id}/progress",
            headers=student_headers,
            json={"progress_percentage": 50.0, "artifacts": {"repo": "url"}, "notes": "En curso"},
        )
        assert r_prog1.status_code == 200
        assert r_prog1.json()["progress_ratio"] == 50.0

        r_prog2 = client.post(
            f"/api/v1/activities/{act_id}/progress",
            headers=student_headers,
            json={"progress_ratio": 100.0, "artifacts": {"repo": "url"}, "notes": "Completado"},
        )
        assert r_prog2.status_code == 200
        assert r_prog2.json()["progress_ratio"] == 100.0

        r_oversize = client.post(
            f"/api/v1/activities/{act_id}/progress",
            headers=student_headers,
            json={"progress_ratio": 50.0, "artifacts": {"blob": "x" * 20_000}},
        )
        assert r_oversize.status_code == 422

        # 6. Admin agrega término al glosario y estudiante consulta árbol + alias /glosario
        r_term = client.post(
            "/api/v1/glossary/",
            headers=admin_headers,
            json={
                "topic": "Python Asíncrono",
                "term": "Corrutina",
                "definition": "Función definida con async def que puede pausarse con await.",
            },
        )
        assert r_term.status_code == 201
        r_tree = client.get("/api/v1/glosario/tree", headers=student_headers)
        assert r_tree.status_code == 200
        assert r_tree.json()[0]["competencia"] == "Python Asíncrono"
        assert client.get("/api/v1/glossary/Inexistente", headers=student_headers).status_code == 404

        # 7. Resumen consolidado (incluyendo degradación explícita) y reclamo de insignia sin emitir diplomas
        with (
            patch(
                "app.services.clients.ServiceClients.get_profile",
                new=AsyncMock(return_value=ServiceResult(ok=True, data={"full_name": "Ada Lovelace", "target_topic": "Python Asíncrono"})),
            ),
            patch(
                "app.services.clients.ServiceClients.get_points",
                new=AsyncMock(return_value=ServiceResult(ok=True, data=6500)),
            ),
            patch(
                "app.services.clients.ServiceClients.get_levels",
                new=AsyncMock(return_value=ServiceResult(ok=True, data=[{"course_id": "c1", "levels": [{"status": "completed"}]}])),
            ),
            patch(
                "app.services.clients.ServiceClients.get_user_certificates",
                new=AsyncMock(return_value=ServiceResult(ok=True, data=[])),
            ),
        ):
            r_summary = client.get("/api/v1/activities/progress-summary", headers=student_headers)
            assert r_summary.status_code == 200
            assert r_summary.json()["learning_topic"] == "Python Asíncrono"
            assert r_summary.json()["modules_completed"] == 1
            assert r_summary.json()["tier_name"] == "Practicante"
            assert r_summary.json()["degraded_services"] == []

            r_ach = client.get("/api/v1/activities/achievements", headers=student_headers)
            assert r_ach.status_code == 200
            assert r_ach.json()["achievements"][0]["unlocked"] is True
            assert r_ach.json()["achievements"][0]["badge_code"] == "BADGE-TIER-1-EXPLORADOR"

            # Reclamo de insignia desbloqueada: éxito con badge_code y SIN emitir certificado PDF
            r_claim = client.post("/api/v1/activities/achievements/1/claim", headers=student_headers)
            assert r_claim.status_code == 200
            assert r_claim.json()["success"] is True
            assert r_claim.json()["badge_code"] == "BADGE-TIER-1-EXPLORADOR"
            assert r_claim.json()["certificate_code"] is None

            # Nivel no desbloqueado devuelve 409 Conflict (no 200 OK)
            r_locked = client.post("/api/v1/activities/achievements/3/claim", headers=student_headers)
            assert r_locked.status_code == 409

        # 8. Degradación explícita cuando gamification falla
        with (
            patch(
                "app.services.clients.ServiceClients.get_profile",
                new=AsyncMock(return_value=ServiceResult(ok=True, data={"target_topic": "IA"})),
            ),
            patch(
                "app.services.clients.ServiceClients.get_points",
                new=AsyncMock(return_value=ServiceResult(ok=False, data=0, degraded=True, error="timeout")),
            ),
            patch(
                "app.services.clients.ServiceClients.get_levels",
                new=AsyncMock(return_value=ServiceResult(ok=True, data=[])),
            ),
        ):
            r_deg = client.get("/api/v1/activities/progress-summary", headers=student_headers)
            assert r_deg.status_code == 200
            assert "gamification" in r_deg.json()["degraded_services"]
            assert client.post("/api/v1/activities/achievements/1/claim", headers=student_headers).status_code == 503

        # 9. Batch sync idempotente de actividades y glosario + listado con progreso
        batch_payload = {
            "course_id": "course-sync-1",
            "topic": "Astronomía",
            "activities": [
                {"level_id": "lvl-a1", "title": "Lección 1", "kind": "lesson", "instructions": "Lee la guía", "content_markdown": "# Estrellas"},
                {"level_id": "lvl-a2", "title": "Lección 2", "kind": "practice", "instructions": "Resuelve el caso"},
            ],
        }
        assert client.post("/api/v1/activities/batch", headers=student_headers, json=batch_payload).status_code == 403
        r_b1 = client.post("/api/v1/activities/batch", headers=internal_headers, json=batch_payload)
        assert r_b1.status_code == 201
        assert r_b1.json()["synced_count"] == 2
        # Repetir batch no duplica filas
        r_b2 = client.post("/api/v1/activities/batch", headers=internal_headers, json=batch_payload)
        assert r_b2.status_code == 201
        listed = client.get("/api/v1/activities/?course_id=course-sync-1", headers=student_headers)
        assert listed.status_code == 200
        assert len(listed.json()) == 2
        first_synced_id = listed.json()[0]["id"]
        assert client.get(f"/api/v1/activities/{first_synced_id}/progress", headers=student_headers).json() is None
        client.post(
            f"/api/v1/activities/{first_synced_id}/progress",
            headers=student_headers,
            json={"progress_ratio": 80.0, "notes": "Apunte de astronomía"},
        )
        got_prog = client.get(f"/api/v1/activities/{first_synced_id}/progress", headers=student_headers)
        assert got_prog.status_code == 200
        assert got_prog.json()["notes"] == "Apunte de astronomía"
        my_all_prog = client.get("/api/v1/activities/progress/me", headers=student_headers)
        assert my_all_prog.status_code == 200
        assert any(p["activity_id"] == first_synced_id for p in my_all_prog.json())

        # Glossary batch idempotente
        gl_batch = {
            "course_id": "course-sync-1",
            "topic": "Astronomía",
            "terms": [
                {"term": "Pársec", "definition": "Unidad de distancia equivalente a ~3.26 años luz."},
                {"term": "Exoplaneta", "definition": "Planeta que orbita una estrella distinta al Sol."},
            ],
        }
        r_gb = client.post("/api/v1/glossary/batch", headers=internal_headers, json=gl_batch)
        assert r_gb.status_code == 201
        assert r_gb.json()["synced_count"] == 2
        r_gb_dup = client.post("/api/v1/glossary/batch", headers=internal_headers, json=gl_batch)
        assert r_gb_dup.status_code == 201
        r_astro = client.get("/api/v1/glossary/Astronomía", headers=student_headers)
        assert r_astro.status_code == 200
        assert len(r_astro.json()["palabras"]) == 2

        # 10. Repaso espaciado SM-2 persistido en servidor
        r_fc = client.get("/api/v1/glossary/flashcards/due?topic=Astronomía", headers=student_headers)
        assert r_fc.status_code == 200
        cards = r_fc.json()
        assert len(cards) == 2
        assert cards[0]["is_due"] is True
        term_id = cards[0]["term_id"]

        r_rev = client.post(
            f"/api/v1/glossary/flashcards/{term_id}/review",
            headers=student_headers,
            json={"quality": 5},
        )
        assert r_rev.status_code == 200
        rev_data = r_rev.json()
        assert rev_data["repetitions"] == 1
        assert rev_data["interval_days"] == 1
        assert rev_data["is_due"] is False

        r_due_only = client.get(
            "/api/v1/glossary/flashcards/due?due_only=true&topic=Astronomía",
            headers=student_headers,
        )
        assert r_due_only.status_code == 200
        assert len(r_due_only.json()) == 1
