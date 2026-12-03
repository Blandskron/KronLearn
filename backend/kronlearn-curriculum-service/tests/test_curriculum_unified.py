"""Tests unitarios, de integración y E2E para KRONLEARN-CURRICULUM-SERVICE."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from kronlearn_shared.contracts import LearnerProfile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _make_rsa_and_token(user_ref: str = "user-55") -> tuple[str, str]:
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
            "groups": ["admin"],
            "token_type": "access",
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
    monkeypatch.setenv("LLM_PROVIDER", "deterministic")
    monkeypatch.setenv("LLM_FALLBACK_CHAIN", "deterministic")
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("IA_CURRICULUM_TOKEN", "curriculum-secret")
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
    import app.models.curriculum  # noqa: F401

    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    return app, token


def test_curriculum_course_design_review_and_training(tmp_path, monkeypatch):
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}", "X-Trace-ID": "trace-kur-1"}

    profile = LearnerProfile(
        user_ref="user-55",
        target_topic="Diseño UX/UI",
        learning_goals=["Crear wireframes accesibles", "Validar flujos con usuarios"],
        prior_knowledge_level="beginner",
        pace="moderate",
    )

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # 1. Diseño completo de curso desde LearnerProfile (Motor Curricular)
        r_design = client.post(
            "/api/v1/curriculum/courses/design",
            headers=headers,
            json=profile.model_dump(mode="json"),
        )
        assert r_design.status_code == 201
        course = r_design.json()
        assert course["topic"] == "Diseño UX/UI"
        assert len(course["modules"]) == 2
        assert sum(len(m["levels"]) for m in course["modules"]) >= 10
        assert course["trace_id"] == "trace-kur-1"

        # 2. Listar cursos diseñados
        r_list = client.get("/api/v1/curriculum/courses/me", headers=headers)
        assert r_list.status_code == 200
        assert len(r_list.json()) == 1

        # 3. Revisión pedagógica que dispara siguiente nivel hacia LEVELS
        mock_resp = MagicMock(status_code=200)
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_resp)) as mock_post:
            r_app = client.patch(
                "/api/v1/curriculum/levels/lvl-1/approve",
                headers=headers,
                json={"user_ref": "user-55", "decision": "approved", "title": "Wireframes"},
            )
            assert r_app.status_code == 200
            assert r_app.json()["next_level_triggered"] is True
            mock_post.assert_awaited_once()

        # 4. QuickTraining vía repositorio (paginado y activo)
        r_qt = client.post(
            "/api/v1/training/",
            headers=headers,
            json={
                "topic": "Diseño UX/UI",
                "title": "Contraste WCAG",
                "question": "¿Qué ratio mínimo exige WCAG AA para texto normal?",
                "option_a": "2.0:1",
                "option_b": "4.5:1",
                "option_c": "1.5:1",
                "option_d": "10:1",
                "correct_option": "B",
            },
        )
        assert r_qt.status_code == 201
        assert len(client.get("/api/v1/training/?topic=UX", headers=headers).json()) == 1
        random_qt = client.get("/api/v1/training/random?topic=UX", headers=headers).json()
        assert "correct_option" not in random_qt
        r_ans = client.post(
            f"/api/v1/training/{random_qt['id']}/answer",
            headers=headers,
            json={"selected_option": "B"},
        )
        assert r_ans.status_code == 200
        assert r_ans.json()["correct"] is True
        assert r_ans.json()["correct_option"] == "B"


def test_training_auto_seeds_when_empty(tmp_path, monkeypatch):
    import importlib
    import app.core.security as sec_mod
    import app.api.v1.training as training_mod
    import app.main as main_mod

    app, token = _build_test_app(tmp_path, monkeypatch)
    importlib.reload(sec_mod)
    importlib.reload(training_mod)
    importlib.reload(main_mod)
    app = main_mod.app
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        res = client.get("/api/v1/training/", headers=headers)
        assert res.status_code == 200
        items = res.json()
        assert len(items) >= 6
        assert all("correct_option" not in item for item in items)
        first = items[0]
        ans = client.post(
            f"/api/v1/training/{first['id']}/answer",
            headers=headers,
            json={"selected_option": "A"},
        )
        assert ans.status_code == 200
        assert "correct" in ans.json()
