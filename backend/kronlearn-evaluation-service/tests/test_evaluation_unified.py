"""Tests unitarios, de integración y E2E para KRONLEARN-EVALUATION-SERVICE."""

from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from kronlearn_shared.contracts import RubricCriterion, RubricLevel, RubricSpec
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _make_rsa_and_token(user_ref: str = "user-77", username: str = "Alan Turing") -> tuple[str, str]:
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
    monkeypatch.setenv("LLM_PROVIDER", "deterministic")
    monkeypatch.setenv("LLM_FALLBACK_CHAIN", "deterministic")
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "")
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
    import app.models.evaluation  # noqa: F401

    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    return app, token


def test_evaluation_rubric_eval_generation_and_forum_flow(tmp_path, monkeypatch):
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}", "X-Trace-ID": "trace-evaluation-1"}

    rubric = RubricSpec(
        title="Rúbrica de Finanzas Personales",
        passing_threshold=65.0,
        criteria=[
            RubricCriterion(
                name="Presupuesto 50/30/20",
                description="Clasifica necesidades, deseos y ahorro",
                weight=1.0,
                levels=[
                    RubricLevel(label="Inicial", score=40.0, description="Incompleto"),
                    RubricLevel(label="Avanzado", score=90.0, description="Completo"),
                ],
            )
        ],
    )

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # 1. Evaluación con rúbrica dinámica sobre temática universal
        long_answer = " ".join(["presupuesto"] * 30)
        r_eval = client.post(
            "/api/v1/evaluation/evaluate-rubric",
            headers=headers,
            json={
                "course_id": "course-fin",
                "module_id": "mod-1",
                "level_id": "lvl-1",
                "topic": "Finanzas Personales",
                "submission_text": long_answer,
                "rubric": rubric.model_dump(mode="json"),
            },
        )
        assert r_eval.status_code == 201
        data = r_eval.json()
        assert data["trace_id"] == "trace-evaluation-1"
        assert data["objective_met"] is True
        # El servidor ignora la rúbrica enviada por el cliente y no expone target_agent
        assert data["rubric_id"] != rubric.rubric_id
        for adaptation in data.get("adaptations", []):
            assert "target_agent" not in adaptation

        # 2. Historial persistido
        r_hist = client.get("/api/v1/evaluation/evaluations/me", headers=headers)
        assert r_hist.status_code == 200
        assert len(r_hist.json()) == 1

        # 3. Generación de preguntas agnóstica al tema
        r_gen = client.post(
            "/api/v1/evaluation/generate-level",
            headers=headers,
            json={
                "topic": "Astrofísica Básica",
                "learning_objectives": ["Comprender la gravedad orbital"],
                "question_count": 3,
            },
        )
        assert r_gen.status_code == 200
        assert r_gen.json()["topic"] == "Astrofísica Básica"
        assert len(r_gen.json()["questions"]) == 1

        # 4. Foro comunitario autenticado sin SQL cross-DB
        assert client.get("/api/v1/forum/current").status_code == 401
        r_ans = client.post(
            "/api/v1/forum/current/answer",
            headers=headers,
            json={"topic": "Astrofísica Básica", "content": "Las órbitas equilibran inercia y gravedad."},
        )
        assert r_ans.status_code == 201
        assert r_ans.json()["author_name"] == "Alan Turing"

        r_forum = client.get("/api/v1/forum/current?topic=Astrofísica", headers=headers)
        assert r_forum.status_code == 200
        assert len(r_forum.json()["answers"]) == 1

        # 4. Transparencia IA (EU AI Act Art. 50) y apelación humana (GDPR Art. 22)
        r_ai = client.get("/api/v1/evaluation/ai-transparency")
        assert r_ai.status_code == 200
        assert r_ai.json()["ai_generated"] is True
        assert r_ai.json()["human_review_available"] is True

        r_appeal = client.post(
            "/api/v1/evaluation/appeal",
            headers=headers,
            json={"evaluation_id": "eval-1", "reason": "Solicito revisión humana de mi rúbrica"},
        )
        assert r_appeal.status_code == 202
        assert r_appeal.json()["status"] == "queued_for_human_review"

        # 5. Analítica de competencias y peer review
        r_analytics = client.get("/api/v1/evaluation/analytics/competencies", headers=headers)
        assert r_analytics.status_code == 200
        assert r_analytics.json()["evaluations_count"] == 1
        assert len(r_analytics.json()["competencies"]) >= 1

        r_peer = client.post(
            "/api/v1/evaluation/peer-review",
            headers=headers,
            json={
                "evaluation_id": "eval-1",
                "clarity_score": 88.0,
                "depth_score": 82.0,
                "feedback": "Argumentación clara y bien estructurada.",
            },
        )
        assert r_peer.status_code == 201
        assert r_peer.json()["overall_score"] == 85.0
