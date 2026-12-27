"""Tests unitarios, de integración y E2E para KRONLEARN-CURRICULUM-SERVICE."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from kronlearn_shared.contracts import LearnerProfile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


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


@pytest.fixture(autouse=True)
def _external_ai_allowed(monkeypatch):
    """Sin learner-profile real en las pruebas: se asume consentimiento de IA externa salvo que una prueba lo cambie."""

    from kronlearn_shared.privacy import ConsentChecker

    async def _allowed(self, user_ref, purpose):
        return True

    # Se parchea la clase compartida para no importar la app antes de configurar el entorno.
    monkeypatch.setattr(ConsentChecker, "has", _allowed)


def serve_profile(monkeypatch, profile):
    """Simula learner-profile: el diseño y la recalibración leen este perfil (no el del cuerpo)."""
    import app.api.v1.curriculum as routes

    async def _fetch(_token):
        return profile

    monkeypatch.setattr(routes, "fetch_learner_profile", _fetch)


def _sign_token(priv_pem: str, user_ref: str = "user-55", groups: list[str] | None = None) -> str:
    return jwt.encode(
        {
            "sub": user_ref,
            "groups": groups if groups is not None else ["admin"],
            "token_type": "access",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        },
        priv_pem,
        algorithm="RS256",
    )


def _make_rsa_and_token(user_ref: str = "user-55") -> tuple[str, str]:
    priv_pem, pub_pem = _make_rsa_pair()
    return pub_pem, _sign_token(priv_pem, user_ref=user_ref, groups=["admin"])


def _build_test_app(tmp_path, monkeypatch, priv_pem: str | None = None, pub_pem: str | None = None):
    if priv_pem is None or pub_pem is None:
        priv_pem, pub_pem = _make_rsa_pair()
    token = _sign_token(priv_pem, user_ref="user-55", groups=["admin"])
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    monkeypatch.setenv("LLM_PROVIDER", "deterministic")
    monkeypatch.setenv("LLM_FALLBACK_CHAIN", "deterministic")
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("IA_CURRICULUM_TOKEN", "curriculum-secret")
    monkeypatch.setenv("INTERNAL_API_KEYS", "curriculum:curriculum-secret")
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
        serve_profile(monkeypatch, profile)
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
            # Ruta registrada en kronlearn-shared, clave propia y quién revisó
            call = mock_post.await_args
            assert call.args[0].endswith("/api/v1/levels/internal/levels/lvl-1/approve")
            assert call.kwargs["headers"]["X-API-KEY"] == "curriculum:curriculum-secret"
            assert call.kwargs["json"]["user_ref"] == "user-55" and call.kwargs["json"]["reviewer_ref"]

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
    app, token = _build_test_app(tmp_path, monkeypatch)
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


def test_rbac_and_route_generate_contract_validation(tmp_path, monkeypatch):
    priv_pem, pub_pem = _make_rsa_pair()
    app, _ = _build_test_app(tmp_path, monkeypatch, priv_pem=priv_pem, pub_pem=pub_pem)

    student_headers = {"Authorization": f"Bearer {_sign_token(priv_pem, user_ref='student-1', groups=['student'])}"}
    reviewer_headers = {"Authorization": f"Bearer {_sign_token(priv_pem, user_ref='rev-1', groups=['Reviewer'])}"}

    with TestClient(app) as client:
        # Estudiante no puede auto-aprobar su nivel
        r_self_approve = client.patch(
            "/api/v1/curriculum/levels/lvl-99/approve",
            headers=student_headers,
            json={"user_ref": "student-1", "decision": "approved"},
        )
        assert r_self_approve.status_code == 403

        # Revisor (case-insensitive) puede registrar needs_revision
        r_rev = client.patch(
            "/api/v1/curriculum/levels/lvl-99/approve",
            headers=reviewer_headers,
            json={"user_ref": "student-1", "decision": "needs_revision", "reviewer_note": "Reforzar ejemplos"},
        )
        assert r_rev.status_code == 200
        assert r_rev.json()["decision"] == "needs_revision"
        assert r_rev.json()["next_level_triggered"] is False

        # Estudiante no puede crear QuickTraining global
        r_qt_forbidden = client.post(
            "/api/v1/training/",
            headers=student_headers,
            json={
                "topic": "Seguridad",
                "title": "RBAC",
                "question": "¿Qué valida RBAC?",
                "option_a": "Roles",
                "option_b": "Colores",
                "option_c": "Fuentes",
                "option_d": "Puertos",
                "correct_option": "A",
            },
        )
        assert r_qt_forbidden.status_code == 403

        # language > 10 chars debe devolver 422 (no 500)
        r_bad_lang = client.post(
            "/api/v1/curriculum/routes/generate",
            headers=student_headers,
            json={"topic": "Arquitectura Cloud", "language": "es-419-extended"},
        )
        assert r_bad_lang.status_code == 422

        # Generación de ruta válida retorna 201
        r_ok_route = client.post(
            "/api/v1/curriculum/routes/generate",
            headers=student_headers,
            json={"topic": "Arquitectura Cloud", "language": "es-CL"},
        )
        assert r_ok_route.status_code == 201
        created_course = r_ok_route.json()
        assert created_course["topic"] == "Arquitectura Cloud"
        course_id = created_course["course_id"]

        # GET /courses/{course_id} y DELETE /courses/{course_id}
        r_get_course = client.get(f"/api/v1/curriculum/courses/{course_id}", headers=student_headers)
        assert r_get_course.status_code == 200
        assert r_get_course.json()["course_id"] == course_id

        # Revisor no puede ver curso privado de otro usuario
        assert client.get(f"/api/v1/curriculum/courses/{course_id}", headers=reviewer_headers).status_code == 404

        # GET /reviews devuelve revisión del estudiante
        r_reviews = client.get("/api/v1/curriculum/reviews?level_id=lvl-99", headers=student_headers)
        assert r_reviews.status_code == 200
        assert len(r_reviews.json()) == 1
        assert r_reviews.json()[0]["decision"] == "needs_revision"

        # Recalibración: remedial_content tiene prioridad sobre accelerate
        recal_payload = {
            "learner_profile": LearnerProfile(
                user_ref="student-1",
                target_topic="Arquitectura Cloud",
                learning_goals=["Diseñar VPCs"],
                prior_knowledge_level="beginner",
                pace="moderate",
            ).model_dump(mode="json"),
            "evaluation_signal": {
                "user_ref": "student-1",
                "course_id": course_id,
                "module_id": "mod-1",
                "level_id": "lvl-99",
                "rubric_id": "rub-1",
                "overall_score": 45.0,
                "objective_met": False,
                "criterion_scores": [
                    {
                        "criterion_id": "crit-1",
                        "criterion_name": "Comprensión",
                        "score": 45.0,
                        "achieved_level": "Inicial",
                        "justification": "Requiere refuerzo en redes",
                    }
                ],
                "knowledge_gaps": ["Subredes CIDR"],
                "personalized_feedback": "Refuerza el cálculo de subredes antes de avanzar.",
                "adaptations": [
                    {"action": "remedial_content", "reason": "Brecha en redes", "target_agent": "curriculum_engine"},
                    {"action": "accelerate", "reason": "Conflicto de señal", "target_agent": "curriculum_engine"},
                ],
            },
        }
        serve_profile(monkeypatch, LearnerProfile(**recal_payload["learner_profile"]))
        r_recal = client.post("/api/v1/curriculum/courses/recalibrate", headers=student_headers, json=recal_payload)
        assert r_recal.status_code == 201, r_recal.text
        recal_course = r_recal.json()
        assert recal_course["title"].startswith("Ruta Recalibrada:")
        assert "Subredes CIDR" in recal_course["learning_outcomes"]
        assert "ritmo relaxed" in recal_course["description"]

        # DELETE /courses/{course_id}
        assert client.delete(f"/api/v1/curriculum/courses/{course_id}", headers=student_headers).status_code == 204
        assert client.get(f"/api/v1/curriculum/courses/{course_id}", headers=student_headers).status_code == 404

        # PATCH y DELETE (soft-delete) de QuickTraining
        r_new_qt = client.post(
            "/api/v1/training/",
            headers=reviewer_headers,
            json={
                "topic": "100% Cloud_Ops",
                "title": "Observabilidad",
                "question": "¿Qué cabecera correlaciona trazas?",
                "option_a": "X-Trace-ID",
                "option_b": "X-Foo",
                "option_c": "X-Bar",
                "option_d": "X-Baz",
                "correct_option": "A",
            },
        )
        assert r_new_qt.status_code == 201
        qt_id = r_new_qt.json()["id"]
        # Wildcards % y _ escapados
        assert len(client.get("/api/v1/training/?topic=100%25%20Cloud_Ops", headers=student_headers).json()) == 1
        r_patch_qt = client.patch(
            f"/api/v1/training/{qt_id}",
            headers=reviewer_headers,
            json={"title": "Observabilidad Distribuida"},
        )
        assert r_patch_qt.status_code == 200
        assert r_patch_qt.json()["title"] == "Observabilidad Distribuida"
        assert client.delete(f"/api/v1/training/{qt_id}", headers=reviewer_headers).status_code == 204
        assert len(client.get("/api/v1/training/?topic=100%25%20Cloud_Ops", headers=student_headers).json()) == 0

        # Endpoints internos DSAR (exportación y supresión) protegidos por X-API-KEY
        assert client.get("/api/v1/curriculum/internal/privacy/export/student-1").status_code == 401
        r_export = client.get(
            "/api/v1/curriculum/internal/privacy/export/student-1",
            headers={"X-API-KEY": "curriculum-secret"},
        )
        assert r_export.status_code == 200
        exported = r_export.json()
        assert exported["user_ref"] == "student-1"
        assert len(exported["course_blueprints"]) >= 1
        assert len(exported["curriculum_reviews"]) >= 1

        r_erase = client.delete(
            "/api/v1/curriculum/internal/privacy/erasure/student-1",
            headers={"X-API-KEY": "curriculum-secret"},
        )
        assert r_erase.status_code == 200
        assert r_erase.json()["course_blueprints_deleted"] >= 1
        assert r_erase.json()["curriculum_reviews_deleted"] >= 1

        r_export_after = client.get(
            "/api/v1/curriculum/internal/privacy/export/student-1",
            headers={"X-API-KEY": "curriculum-secret"},
        )
        assert r_export_after.json()["course_blueprints"] == []
        assert r_export_after.json()["curriculum_reviews"] == []


def test_pedagogical_coherence_fallback_and_recalibrate_accelerate(tmp_path, monkeypatch):
    from kronlearn_shared.ai import clear_llm_gateway_cache
    from kronlearn_shared.contracts import CourseBlueprint
    from kronlearn_shared.orchestration import validate_pedagogical_coherence

    clear_llm_gateway_cache()
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}

    # Simula un CourseBlueprint incoherente (sin learning_outcomes ni módulos)
    incoherent = CourseBlueprint.model_construct(
        course_id="bad-course",
        user_ref="user-55",
        topic="Tema Incoherente",
        title="Curso Vacío",
        description="Inválido",
        target_profile_id="prof-1",
        learning_outcomes=[],
        modules=[],
        glossary_terms={},
    )

    with TestClient(app) as client:
        with patch(
            "kronlearn_shared.ai.LLMGateway.generate_structured",
            new=AsyncMock(return_value=incoherent),
        ):
            r = client.post(
                "/api/v1/curriculum/routes/generate",
                headers=headers,
                json={"topic": "Seguridad Cloud", "language": "es"},
            )
            assert r.status_code == 201
            bp = CourseBlueprint.model_validate(r.json())
            assert bp.topic == "Seguridad Cloud"
            assert validate_pedagogical_coherence(bp) == []
            assert sum(len(m.levels) for m in bp.modules) >= 10

        # Recalibración solo accelerate (beginner -> intermediate, ritmo intensive)
        recal_acc = {
            "learner_profile": LearnerProfile(
                user_ref="user-55",
                target_topic="Seguridad Cloud",
                learning_goals=["Implementar IAM"],
                prior_knowledge_level="beginner",
                pace="moderate",
            ).model_dump(mode="json"),
            "evaluation_signal": {
                "user_ref": "user-55",
                "course_id": bp.course_id,
                "module_id": "mod-1",
                "level_id": "lvl-1",
                "rubric_id": "rub-1",
                "overall_score": 96.0,
                "objective_met": True,
                "criterion_scores": [
                    {
                        "criterion_id": "c1",
                        "criterion_name": "Dominio",
                        "score": 96.0,
                        "achieved_level": "Avanzado",
                        "justification": "Excelente",
                    }
                ],
                "personalized_feedback": "Sobresaliente, listo para acelerar.",
                "adaptations": [
                    {"action": "accelerate", "reason": "Dominio superior", "target_agent": "curriculum_engine"},
                    {"action": "change_modality", "reason": "Mayor práctica", "target_agent": "curriculum_engine"},
                ],
            },
        }
        serve_profile(monkeypatch, LearnerProfile(**recal_acc["learner_profile"]))
        r_acc = client.post("/api/v1/curriculum/courses/recalibrate", headers=headers, json=recal_acc)
        assert r_acc.status_code == 201
        assert "nivel intermediate" in r_acc.json()["description"]
        assert "ritmo intensive" in r_acc.json()["description"]


def test_review_levels_failure_and_training_edge_cases(tmp_path, monkeypatch):
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        # LEVELS_URL falla con 503 -> next_level_triggered=False pero revisión persiste
        mock_503 = MagicMock(status_code=503, text="Service Unavailable", content=b"Service Unavailable")
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_503)):
            r_app = client.patch(
                "/api/v1/curriculum/levels/lvl-503/approve",
                headers=headers,
                json={"user_ref": "user-55", "decision": "approved", "title": "Nivel 503"},
            )
            assert r_app.status_code == 200
            assert r_app.json()["next_level_triggered"] is False

        r_rev_list = client.get("/api/v1/curriculum/reviews?level_id=lvl-503", headers=headers)
        assert r_rev_list.status_code == 200
        assert len(r_rev_list.json()) == 1

        # Training edge cases: 404 en IDs inexistentes, random sin coincidencias y paginación
        assert client.get("/api/v1/training/random?topic=TemaInexistenteXYZ", headers=headers).status_code == 404
        assert client.post(
            "/api/v1/training/non-existent-id/answer",
            headers=headers,
            json={"selected_option": "A"},
        ).status_code == 404
        assert client.patch(
            "/api/v1/training/non-existent-id",
            headers=headers,
            json={"title": "Nuevo"},
        ).status_code == 404
        assert client.delete("/api/v1/training/non-existent-id", headers=headers).status_code == 404

        page = client.get("/api/v1/training/?limit=2&offset=1", headers=headers)
        assert page.status_code == 200
        assert len(page.json()) == 2


def test_design_uses_server_profile_and_respects_external_ai_consent(tmp_path, monkeypatch):
    """El cliente no puede imponer su perfil; sin consentimiento de IA externa se diseña en modo local."""
    from fastapi import HTTPException

    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}
    server = LearnerProfile(
        user_ref="user-55", target_topic="Bases de datos", learning_goals=["Modelar esquemas"], status="diagnosed"
    )
    serve_profile(monkeypatch, server)

    import app.api.v1.curriculum as routes
    from app.services.curriculum_service import CurriculumAIService

    modes: list[bool] = []
    original = CurriculumAIService._gateway

    def _spy(external_allowed=True):
        modes.append(external_allowed)
        return original(external_allowed)

    async def _denied(_user_ref):
        return False

    monkeypatch.setattr(CurriculumAIService, "_gateway", staticmethod(_spy))
    monkeypatch.setattr(routes, "external_ai_allowed", _denied)

    forged = server.model_copy(update={"target_topic": "Tema inventado", "user_ref": "otra"}).model_dump(mode="json")
    with TestClient(app) as client:
        r = client.post("/api/v1/curriculum/courses/design", headers=headers, json=forged)
        assert r.status_code == 201, r.text
        assert r.json()["topic"] == "Bases de datos" and r.json()["user_ref"] == "user-55"
        assert modes and set(modes) == {False}

        async def _missing(_token):
            raise HTTPException(status_code=409, detail={"code": "profile_required", "message": "x"})

        monkeypatch.setattr(routes, "fetch_learner_profile", _missing)
        r = client.post("/api/v1/curriculum/courses/design", headers=headers, json={})
        assert r.status_code == 409


def test_fetch_learner_profile_maps_profile_service_answers(monkeypatch):
    """404 → 409 profile_required; diagnóstico pendiente → 409; caído → 503; diagnosticado → perfil."""
    import asyncio

    from fastapi import HTTPException
    from kronlearn_shared.http import InternalServiceClient, ServiceResult

    from app.services import profile_source

    answers: dict = {}

    async def _get_json(self, url, *, token=None, api_key=None, default):
        answers["url"] = url
        return answers["result"]

    monkeypatch.setattr(InternalServiceClient, "get_json", _get_json)
    base = {"user_ref": "u1", "target_topic": "SQL", "learning_goals": ["x"]}

    for result, expected in (
        (ServiceResult(ok=False, data={}, status_code=404), 409),
        (ServiceResult(ok=False, data={}, status_code=503, degraded=True), 503),
        (ServiceResult(ok=True, data={**base, "status": "draft"}, status_code=200), 409),
    ):
        answers["result"] = result
        with pytest.raises(HTTPException) as exc:
            asyncio.run(profile_source.fetch_learner_profile("tok"))
        assert exc.value.status_code == expected

    answers["result"] = ServiceResult(ok=True, data={**base, "status": "diagnosed"}, status_code=200)
    assert asyncio.run(profile_source.fetch_learner_profile("tok")).target_topic == "SQL"
    assert answers["url"].endswith("/api/v1/profile/me")



def test_provider_exposes_registered_course_route(tmp_path, monkeypatch):
    """Contrato: learning-paths pide el blueprint en CURRICULUM_ENDPOINTS["course_me"] y recibe un CourseBlueprint."""
    from kronlearn_shared.contracts import CURRICULUM_ENDPOINTS

    app, _ = _build_test_app(tmp_path, monkeypatch)
    method, path = CURRICULUM_ENDPOINTS["course_me"]
    operation = app.openapi()["paths"].get(path, {}).get(method.lower())
    assert operation is not None, f"curriculum no expone {method} {path}"
    schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert schema["$ref"].rsplit("/", 1)[-1] == "CourseBlueprint"
