"""Tests unitarios, de integración y E2E para KRONLEARN-EVALUATION-SERVICE."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from kronlearn_shared.contracts import RubricCriterion, RubricLevel, RubricSpec
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture(autouse=True)
def consents(monkeypatch):
    """learner-profile simulado: por defecto el estudiante consintió todo; cada prueba puede cambiarlo."""
    from kronlearn_shared.privacy import ConsentChecker

    granted = {"purposes": frozenset({"educational_profiling", "ai_external_processing", "affective_coaching"})}

    async def _granted(self, user_ref):
        return granted["purposes"]

    monkeypatch.setattr(ConsentChecker, "granted", _granted)
    return granted


def _make_rsa_pair() -> tuple[str, str]:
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


def _sign_token(priv_pem: str, user_ref: str = "user-77", username: str = "Alan Turing", groups: list[str] | None = None) -> str:
    return jwt.encode(
        {
            "sub": user_ref,
            "username": username,
            "groups": groups if groups is not None else ["student"],
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        },
        priv_pem,
        algorithm="RS256",
    )


def _build_test_app(tmp_path, monkeypatch):
    priv_pem, pub_pem = _make_rsa_pair()
    token = _sign_token(priv_pem, user_ref="user-77", username="Alan Turing")
    peer_token = _sign_token(priv_pem, user_ref="user-88", username="Ada Lovelace")
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    monkeypatch.setenv("LLM_PROVIDER", "deterministic")
    monkeypatch.setenv("LLM_FALLBACK_CHAIN", "deterministic")
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "http://localhost:4200")
    monkeypatch.setenv("INTERNAL_API_KEYS", "levels:levels-secret,challenges:challenges-secret")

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

    return app, token, peer_token


def test_evaluation_rubric_eval_generation_and_forum_flow(tmp_path, monkeypatch):
    app, token, peer_token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}", "X-Trace-ID": "trace-evaluation-1"}
    peer_headers = {"Authorization": f"Bearer {peer_token}"}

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

        # 3. Generación de preguntas: solo learning-paths (`levels`); sin modelo responde fallback sin inventar
        gen_body = {
            "topic": "Astrofísica Básica",
            "level_title": "Órbitas",
            "learning_objectives": ["Comprender la gravedad orbital"],
            "question_count": 3,
        }
        gen_url = "/api/v1/evaluation/internal/questions/generate"
        assert client.post("/api/v1/evaluation/generate-level", headers=headers, json=gen_body).status_code == 404
        assert client.post(gen_url, headers=headers, json=gen_body).status_code == 401
        assert client.post(gen_url, headers={"X-API-KEY": "challenges:challenges-secret"}, json=gen_body).status_code == 403
        r_gen = client.post(gen_url, headers={"X-API-KEY": "levels:levels-secret"}, json=gen_body)
        assert r_gen.status_code == 200
        assert r_gen.json()["topic"] == "Astrofísica Básica"
        assert r_gen.json()["source"] == "fallback"
        assert r_gen.json()["questions"] == []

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

        eval_id = data["evaluation_id"]

        # Apelación sobre evaluación inexistente -> 404; sobre evaluación ajena -> 403; propia -> 202
        assert client.post(
            "/api/v1/evaluation/appeal",
            headers=headers,
            json={"evaluation_id": "non-existent", "reason": "Solicito revisión humana"},
        ).status_code == 404
        assert client.post(
            "/api/v1/evaluation/appeal",
            headers=peer_headers,
            json={"evaluation_id": eval_id, "reason": "Intento apelar evaluación ajena"},
        ).status_code == 403

        r_appeal = client.post(
            "/api/v1/evaluation/appeal",
            headers=headers,
            json={"evaluation_id": eval_id, "reason": "Solicito revisión humana de mi rúbrica"},
        )
        assert r_appeal.status_code == 202
        assert r_appeal.json()["status"] == "queued_for_human_review"

        # 5. Analítica de competencias y peer review (bloquea auto-revisión y persiste en BD)
        r_analytics = client.get("/api/v1/evaluation/analytics/competencies", headers=headers)
        assert r_analytics.status_code == 200
        assert r_analytics.json()["evaluations_count"] == 1
        assert len(r_analytics.json()["competencies"]) >= 1

        assert client.post(
            "/api/v1/evaluation/peer-review",
            headers=headers,
            json={
                "evaluation_id": eval_id,
                "clarity_score": 88.0,
                "depth_score": 82.0,
                "feedback": "Intento de auto-revisión.",
            },
        ).status_code == 403

        r_peer = client.post(
            "/api/v1/evaluation/peer-review",
            headers=peer_headers,
            json={
                "evaluation_id": eval_id,
                "clarity_score": 88.0,
                "depth_score": 82.0,
                "feedback": "Argumentación clara y bien estructurada.",
            },
        )
        assert r_peer.status_code == 201
        assert r_peer.json()["overall_score"] == 85.0
        assert r_peer.json()["peer_review_id"]

        # 6. Detalle de evaluación, listado de peer reviews y gestión de apelaciones
        r_detail = client.get(f"/api/v1/evaluation/evaluations/{eval_id}", headers=headers)
        assert r_detail.status_code == 200
        assert r_detail.json()["evaluation_id"] == eval_id
        assert client.get(f"/api/v1/evaluation/evaluations/{eval_id}", headers=peer_headers).status_code == 403

        r_peers_list = client.get(f"/api/v1/evaluation/peer-reviews?evaluation_id={eval_id}", headers=headers)
        assert r_peers_list.status_code == 200
        assert len(r_peers_list.json()) == 1

        appeal_id = r_appeal.json()["appeal_id"]
        assert client.get("/api/v1/evaluation/appeals", headers=headers).status_code == 200
        assert len(client.get("/api/v1/evaluation/appeals", headers=headers).json()) == 1

        # Estudiante no puede resolver apelación -> 403
        assert client.patch(
            f"/api/v1/evaluation/appeals/{appeal_id}",
            headers=headers,
            json={"status": "approved", "resolution_note": "Auto-resolución inválida"},
        ).status_code == 403


def test_reviewer_can_resolve_appeal_and_list_all(tmp_path, monkeypatch):
    priv_pem, pub_pem = _make_rsa_pair()
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    monkeypatch.setenv("LLM_PROVIDER", "deterministic")
    monkeypatch.setenv("LLM_FALLBACK_CHAIN", "deterministic")

    from app.core.config import get_settings
    get_settings.cache_clear()

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    import app.db.session as session_mod
    import app.models.evaluation  # noqa: F401
    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    student_headers = {"Authorization": f"Bearer {_sign_token(priv_pem, user_ref='stu-1', groups=['student'])}"}
    reviewer_headers = {"Authorization": f"Bearer {_sign_token(priv_pem, user_ref='rev-1', groups=['Reviewer'])}"}

    with TestClient(app) as client:
        r_eval = client.post(
            "/api/v1/evaluation/evaluate-rubric",
            headers=student_headers,
            json={"topic": "Cálculo", "submission_text": "Derivada de una función polinómica paso a paso."},
        )
        assert r_eval.status_code == 201
        eval_id = r_eval.json()["evaluation_id"]

        r_appeal = client.post(
            "/api/v1/evaluation/appeal",
            headers=student_headers,
            json={"evaluation_id": eval_id, "reason": "Solicito revisión de criterio de aplicación"},
        )
        assert r_appeal.status_code == 202
        appeal_id = r_appeal.json()["appeal_id"]

        r_resolve = client.patch(
            f"/api/v1/evaluation/appeals/{appeal_id}",
            headers=reviewer_headers,
            json={"status": "resolved", "resolution_note": "Puntaje revisado y confirmado."},
        )
        assert r_resolve.status_code == 200
        assert r_resolve.json()["status"] == "resolved"
        assert r_resolve.json()["reviewer_ref"] == "rev-1"
        assert r_resolve.json()["resolved_at"] is not None


def test_forum_moderation_and_dsar_privacy_endpoints(tmp_path, monkeypatch):
    priv_pem, pub_pem = _make_rsa_pair()
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    monkeypatch.setenv("LLM_PROVIDER", "deterministic")
    monkeypatch.setenv("LLM_FALLBACK_CHAIN", "deterministic")
    monkeypatch.setenv("INTERNAL_API_KEYS", "eval-dsar-secret")

    from app.core.config import get_settings
    get_settings.cache_clear()

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    import app.db.session as session_mod
    import app.models.evaluation  # noqa: F401
    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    student_headers = {"Authorization": f"Bearer {_sign_token(priv_pem, user_ref='stu-dsar', groups=['student'])}"}
    other_headers = {"Authorization": f"Bearer {_sign_token(priv_pem, user_ref='stu-other', groups=['student'])}"}
    reviewer_headers = {"Authorization": f"Bearer {_sign_token(priv_pem, user_ref='rev-mod', groups=['reviewer'])}"}

    with TestClient(app) as client:
        # Moderación de foro: estudiante no puede crear prompt (403); revisor sí (201)
        assert client.post(
            "/api/v1/forum/prompts",
            headers=student_headers,
            json={"topic": "Ética IA", "question_text": "¿Cómo auditar modelos generativos?"},
        ).status_code == 403
        r_prompt = client.post(
            "/api/v1/forum/prompts",
            headers=reviewer_headers,
            json={"topic": "Ética IA", "question_text": "¿Cómo auditar modelos generativos?"},
        )
        assert r_prompt.status_code == 201

        r_ans = client.post(
            "/api/v1/forum/current/answer",
            headers=student_headers,
            json={"topic": "Ética IA", "content": "Con rúbricas transparentes y revisión humana."},
        )
        assert r_ans.status_code == 201
        ans_id = r_ans.json()["id"]

        # Otro estudiante no puede borrar respuesta ajena (403); propietario sí (204)
        assert client.delete(f"/api/v1/forum/answers/{ans_id}", headers=other_headers).status_code == 403
        assert client.delete(f"/api/v1/forum/answers/{ans_id}", headers=student_headers).status_code == 204

        # Generar datos para DSAR export/erasure
        r_eval = client.post(
            "/api/v1/evaluation/evaluate-rubric",
            headers=student_headers,
            json={"topic": "Ética IA", "submission_text": "Evaluación con evidencia verificable."},
        )
        eval_id = r_eval.json()["evaluation_id"]
        client.post(
            "/api/v1/evaluation/appeal",
            headers=student_headers,
            json={"evaluation_id": eval_id, "reason": "Revisión humana solicitada"},
        )

        # Sin X-API-KEY -> 401
        assert client.get("/api/v1/evaluation/internal/privacy/export/stu-dsar").status_code == 401

        r_exp = client.get(
            "/api/v1/evaluation/internal/privacy/export/stu-dsar",
            headers={"X-API-KEY": "eval-dsar-secret"},
        )
        assert r_exp.status_code == 200
        assert len(r_exp.json()["evaluations"]) == 1
        assert len(r_exp.json()["evaluation_appeals"]) == 1

        r_del = client.delete(
            "/api/v1/evaluation/internal/privacy/erasure/stu-dsar",
            headers={"X-API-KEY": "eval-dsar-secret"},
        )
        assert r_del.status_code == 200
        assert r_del.json()["evaluations_deleted"] == 1
        assert r_del.json()["evaluation_appeals_deleted"] == 1

        r_exp_after = client.get(
            "/api/v1/evaluation/internal/privacy/export/stu-dsar",
            headers={"X-API-KEY": "eval-dsar-secret"},
        )
        assert r_exp_after.json()["evaluations"] == []
        assert r_exp_after.json()["evaluation_appeals"] == []


def test_forum_wildcard_escaping_and_pagination_edge_cases(tmp_path, monkeypatch):
    priv_pem, pub_pem = _make_rsa_pair()
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    monkeypatch.setenv("LLM_PROVIDER", "deterministic")
    monkeypatch.setenv("LLM_FALLBACK_CHAIN", "deterministic")

    from app.core.config import get_settings
    get_settings.cache_clear()

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    import app.db.session as session_mod
    import app.models.evaluation  # noqa: F401
    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    headers = {"Authorization": f"Bearer {_sign_token(priv_pem, user_ref='stu-edge', groups=['student'])}"}
    rev_headers = {"Authorization": f"Bearer {_sign_token(priv_pem, user_ref='rev-edge', groups=['reviewer'])}"}

    with TestClient(app) as client:
        # 2 evaluaciones para probar paginación en /evaluations/me
        for i in range(2):
            assert client.post(
                "/api/v1/evaluation/evaluate-rubric",
                headers=headers,
                json={"topic": f"Tema {i}", "submission_text": "Evidencia suficiente para evaluar criterio."},
            ).status_code == 201

        r_page = client.get("/api/v1/evaluation/evaluations/me?limit=1&offset=1", headers=headers)
        assert r_page.status_code == 200
        assert len(r_page.json()) == 1

        # 404 en recursos inexistentes
        assert client.get("/api/v1/evaluation/evaluations/no-such-id", headers=headers).status_code == 404
        assert client.patch(
            "/api/v1/evaluation/appeals/no-such-id",
            headers=rev_headers,
            json={"status": "resolved"},
        ).status_code == 404
        assert client.delete("/api/v1/forum/answers/no-such-id", headers=headers).status_code == 404

        # Respuesta de 1 carácter en foro -> 422
        assert client.post(
            "/api/v1/forum/current/answer",
            headers=headers,
            json={"topic": "100% Ética_IA", "content": "x"},
        ).status_code == 422

        # Comodines % y _ escapados en búsqueda de debate
        assert client.post(
            "/api/v1/forum/prompts",
            headers=rev_headers,
            json={"topic": "100% Ética_IA", "question_text": "¿Qué controles exige el 100% de trazabilidad?"},
        ).status_code == 201
        r_cur = client.get("/api/v1/forum/current?topic=100%25%20%C3%89tica_IA", headers=headers)
        assert r_cur.status_code == 200
        assert r_cur.json()["topic"] == "100% Ética_IA"


def test_submission_stays_local_without_external_ai_consent(tmp_path, monkeypatch, consents):
    """Sin `ai_external_processing` la entrega del estudiante se evalúa solo con modelos locales."""
    app, token, _ = _build_test_app(tmp_path, monkeypatch)
    from app.services.ai_evaluator import EvaluationAIService

    modes: list[bool] = []
    original = EvaluationAIService._gateway

    def _spy(external_allowed: bool = True):
        modes.append(external_allowed)
        return original(external_allowed)

    monkeypatch.setattr(EvaluationAIService, "_gateway", staticmethod(_spy))
    body = {
        "course_id": "c",
        "module_id": "m",
        "level_id": "l",
        "topic": "SQL",
        "submission_text": " ".join(["consulta"] * 30),
    }
    with TestClient(app) as client:
        headers = {"Authorization": f"Bearer {token}"}
        assert client.post("/api/v1/evaluation/evaluate-rubric", headers=headers, json=body).status_code == 201
        consents["purposes"] = frozenset({"educational_profiling"})
        assert client.post("/api/v1/evaluation/evaluate-rubric", headers=headers, json=body).status_code == 201
    assert modes == [True, False]


def test_generated_questions_are_validated_and_deduplicated(monkeypatch):
    """Un modelo que repite preguntas o pide más de las solicitadas no llega tal cual a learning-paths."""
    import asyncio

    from kronlearn_shared.contracts import QuestionGenerationRequestContract

    from app.services.ai_evaluator import EvaluationAIService, _QuestionsEnvelope

    item = {"options": ["A1", "B1", "C1", "D1"], "correct_index": 2, "explanation": "Porque C1 cumple el objetivo."}
    envelope = _QuestionsEnvelope.model_validate(
        {
            "questions": [
                {"question": "¿Pregunta uno?", **item},
                {"question": "¿pregunta UNO?", **item},
                {"question": "¿Pregunta dos?", **item},
                {"question": "¿Pregunta tres?", **item},
            ]
        }
    )

    class _Gateway:
        async def generate_structured(self, **_kwargs):
            return envelope

    monkeypatch.setattr(EvaluationAIService, "_gateway", staticmethod(lambda external_allowed=True: _Gateway()))
    result = asyncio.run(
        EvaluationAIService.generate_questions(
            QuestionGenerationRequestContract(topic="SQL", learning_objectives=["Leer filas"], question_count=2)
        )
    )
    assert result.source == "llm"
    assert [q.question for q in result.questions] == ["¿Pregunta uno?", "¿Pregunta dos?"]
    assert result.questions[0].correct_index == 2
