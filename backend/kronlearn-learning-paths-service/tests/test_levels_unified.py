"""Tests unitarios, de integración y E2E para KRONLEARN-LEVELS-SERVICE."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _make_rsa_and_token(user_ref: str = "user-88", username: str = "Grace Hopper") -> tuple[str, str]:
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
    monkeypatch.setenv("INTERNAL_API_KEYS", "curriculum-secret")
    monkeypatch.setenv("IA_LEVELS_TOKEN", "levels-secret")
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
    import app.models.level  # noqa: F401

    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    return app, token


def test_levels_per_course_unlocking_server_eval_and_cert(tmp_path, monkeypatch):
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}", "X-Trace-ID": "trace-lvl-1"}

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # Crear Curso 1 (1 nivel) y Curso 2 (1 nivel)
        c1 = client.post(
            "/api/v1/levels/courses",
            headers=headers,
            json={
                "topic": "Compiladores",
                "title": "Compiladores I",
                "levels": [
                    {
                        "order_index": 1,
                        "title": "Análisis Léxico",
                        "passing_threshold": 70.0,
                        "questions": [
                            {
                                "prompt": "¿Qué produce el lexer?",
                                "options": {"A": "Tokens", "B": "AST"},
                                "correct_option": "A",
                            }
                        ],
                    }
                ],
            },
        ).json()

        c2 = client.post(
            "/api/v1/levels/courses",
            headers=headers,
            json={
                "topic": "Música",
                "title": "Armonía Moderna",
                "levels": [
                    {
                        "order_index": 1,
                        "title": "Intervalos",
                        "passing_threshold": 70.0,
                        "questions": [
                            {
                                "prompt": "¿Cuántos semitonos tiene una quinta justa?",
                                "options": {"A": "5", "B": "7"},
                                "correct_option": "B",
                            }
                        ],
                    }
                ],
            },
        ).json()

        c1_lvl_id = c1["levels"][0]["id"]
        c2_lvl_id = c2["levels"][0]["id"]

        # Preguntas públicas NO exponen correct_option
        qs = client.get(f"/api/v1/levels/{c1_lvl_id}/questions", headers=headers).json()
        assert "correct_option" not in qs[0]

        # Evaluar Curso 1 (respuesta correcta en BD) -> emite certificado con "Grace Hopper"
        cert_resp = MagicMock(status_code=201)
        cert_resp.json.return_value = {"certificate_code": "CERT-2026-COMP1"}
        gam_resp = MagicMock(status_code=200)

        with patch("httpx.AsyncClient.post", new=AsyncMock(side_effect=[gam_resp, gam_resp, cert_resp])):
            r_eval = client.post(
                "/api/v1/levels/evaluate",
                headers=headers,
                json={
                    "level_id": c1_lvl_id,
                    "answers": [{"question_id": qs[0]["id"], "selected_option": "A"}],
                },
            )
            assert r_eval.status_code == 200
            assert r_eval.json()["passed"] is True
            assert r_eval.json()["course_completed"] is True
            assert r_eval.json()["certificate_code"] == "CERT-2026-COMP1"

        # Bug fix check: Curso 2 nivel 1 debe seguir DESBLOQUEADO tras completar Curso 1
        trees = client.get("/api/v1/levels/me", headers=headers).json()
        c2_tree = next(t for t in trees if t["course_id"] == c2["course_id"])
        assert c2_tree["levels"][0]["id"] == c2_lvl_id
        assert c2_tree["levels"][0]["locked"] is False

        # Endpoint interno con X-API-KEY
        assert client.post("/api/v1/levels/user-88/generate-next").status_code == 401
        assert (
            client.post(
                "/api/v1/levels/user-88/generate-next",
                headers={"X-API-KEY": "curriculum-secret"},
            ).status_code
            == 202
        )

        # ARCO: profile exporta y suprime cursos personalizados y progreso; el catálogo compartido queda
        import app.db.session as session_mod
        from app.models.level import Course

        with session_mod.SessionLocal() as db:
            db.add(Course(user_ref="user-88", topic="Catálogo", title="Curso semilla", is_catalog_seed=True))
            db.commit()

        privacy = "/api/v1/levels/internal/privacy"
        internal = {"X-API-KEY": "curriculum-secret"}
        assert client.get(f"{privacy}/export/user-88", headers=headers).status_code == 401
        exported = client.get(f"{privacy}/export/user-88", headers=internal).json()
        assert exported["service"] == "learning-paths"
        assert {c["title"] for c in exported["courses"]} == {"Compiladores I", c2_tree["title"]}
        assert any(p["passed"] for p in exported["level_progress"])
        assert exported["course_completions"][0]["certificate_code"] == "CERT-2026-COMP1"

        erased = client.delete(f"{privacy}/erasure/user-88", headers=internal).json()["deleted"]
        assert erased["courses"] == 2 and erased["course_levels"] == 2 and erased["level_questions"] >= 2
        assert erased["user_level_progress"] >= 1 and erased["user_course_completions"] == 1
        remaining = client.get("/api/v1/levels/me", headers=headers).json()
        assert [c["title"] for c in remaining] == ["Curso semilla"]  # el catálogo no se borra
        with session_mod.SessionLocal() as db:
            assert db.query(Course).filter(Course.is_catalog_seed.is_(True)).count() == 1
        again = client.delete(f"{privacy}/erasure/user-88", headers=internal).json()["deleted"]
        assert set(again.values()) == {0}


def test_levels_security_locked_and_duplicate_answers(tmp_path, monkeypatch):
    import importlib
    import app.core.security as sec_mod
    import app.api.v1.levels as levels_mod
    import app.main as main_mod

    app, token = _build_test_app(tmp_path, monkeypatch)
    importlib.reload(sec_mod)
    importlib.reload(levels_mod)
    importlib.reload(main_mod)
    app = main_mod.app
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        course = client.post(
            "/api/v1/levels/courses",
            headers=headers,
            json={
                "topic": "Seguridad",
                "title": "AppSec 101",
                "levels": [
                    {
                        "order_index": 1,
                        "title": "Nivel 1",
                        "passing_threshold": 50.0,
                        "questions": [
                            {"prompt": "Q1", "options": {"A": "1", "B": "2"}, "correct_option": "A"},
                            {"prompt": "Q2", "options": {"A": "1", "B": "2"}, "correct_option": "B"},
                        ],
                    },
                    {
                        "order_index": 2,
                        "title": "Nivel 2",
                        "passing_threshold": 50.0,
                        "questions": [
                            {"prompt": "Q3", "options": {"A": "1", "B": "2"}, "correct_option": "A"},
                        ],
                    },
                ],
            },
        ).json()

        lvl1_id = course["levels"][0]["id"]
        lvl2_id = course["levels"][1]["id"]

        # Nivel 2 bloqueado no permite leer preguntas ni evaluar
        assert client.get(f"/api/v1/levels/{lvl2_id}/questions", headers=headers).status_code == 403
        assert (
            client.post(
                "/api/v1/levels/evaluate",
                headers=headers,
                json={"level_id": lvl2_id, "answers": [{"question_id": "q-fake", "selected_option": "A"}]},
            ).status_code
            == 403
        )

        # Respuestas duplicadas para la misma pregunta son rechazadas (400)
        qs1 = client.get(f"/api/v1/levels/{lvl1_id}/questions", headers=headers).json()
        dup_resp = client.post(
            "/api/v1/levels/evaluate",
            headers=headers,
            json={
                "level_id": lvl1_id,
                "answers": [
                    {"question_id": qs1[0]["id"], "selected_option": "A"},
                    {"question_id": qs1[0]["id"], "selected_option": "A"},
                ],
            },
        )
        assert dup_resp.status_code == 400


def test_materialize_blueprint_generates_min_10_questions_with_hints(tmp_path, monkeypatch):
    import importlib
    import app.core.security as sec_mod
    import app.api.v1.levels as levels_mod
    import app.main as main_mod

    app, token = _build_test_app(tmp_path, monkeypatch)
    importlib.reload(sec_mod)
    importlib.reload(levels_mod)
    importlib.reload(main_mod)
    app = main_mod.app
    headers = {"Authorization": f"Bearer {token}"}

    blueprint_payload = {
        "user_ref": "user-88",
        "topic": "Finanzas Personales",
        "title": "Ruta Personalizada: Finanzas Personales",
        "description": "Curso práctico de presupuesto e inversión",
        "target_profile_id": "prof-fin-1",
        "learning_outcomes": ["Dominar presupuesto personal", "Construir un fondo de emergencia"],
        "modules": [
            {
                "order": 1,
                "title": "Módulo 1: Fundamentos",
                "description": "Fundamentos prácticos de presupuesto",
                "levels": [
                    {
                        "order": 1,
                        "title": "Presupuesto Inteligente",
                        "learning_objectives": ["Aplicar la regla 50/30/20", "Construir un fondo de emergencia"],
                        "activities": [
                            {
                                "title": "Taller de presupuesto",
                                "kind": "practice",
                                "instructions": "Clasifica tus ingresos mensuales con la regla 50/30/20.",
                            }
                        ],
                        "rubric": {
                            "rubric_id": "rub-fin-1",
                            "title": "Rúbrica Presupuesto",
                            "passing_threshold": 70.0,
                            "evaluation_methodology": "quiz_auto",
                            "criteria": [
                                {
                                    "name": "Comprensión",
                                    "description": "Domina los conceptos clave del nivel",
                                    "weight": 1.0,
                                    "levels": [
                                        {"label": "Inicial", "score": 50.0, "description": "Comprensión parcial"},
                                        {"label": "Logrado", "score": 100.0, "description": "Comprensión completa"},
                                    ],
                                }
                            ],
                        },
                    }
                ],
            }
        ],
    }

    with TestClient(app) as client:
        mat = client.post("/api/v1/levels/courses/materialize", headers=headers, json=blueprint_payload)
        assert mat.status_code == 201
        levels = mat.json()["levels"]
        assert len(levels) >= 10
        lvl_id = levels[0]["id"]

        qs_resp = client.get(f"/api/v1/levels/{lvl_id}/questions", headers=headers)
        assert qs_resp.status_code == 200
        qs = qs_resp.json()
        assert len(qs) >= 10
        for q in qs:
            assert "correct_option" not in q
            assert q.get("hint") and len(q["hint"].strip()) > 10
            assert set(q["options"].keys()) == {"A", "B", "C", "D"}
