"""Tests unitarios, de integración y E2E para KRONLEARN-LEVELS-SERVICE."""

from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient
from kronlearn_shared.security import KronIAMMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


INTERNAL_KEYS = "levels:levels-secret,curriculum:curriculum-secret,profile:profile-secret,ops:ops-secret"
_ACTIVE_KRONIAM: KronIAMMock | None = None


def issue_token(
    user_ref: str = "user-88", username: str = "Grace Hopper", roles: list[str] | None = None
) -> str:
    assert _ACTIVE_KRONIAM is not None
    return _ACTIVE_KRONIAM.issue_token(user_ref, username=username, roles=roles or [])


def _build_test_app(tmp_path, monkeypatch, roles: list[str] | None = None):
    global _ACTIVE_KRONIAM
    _ACTIVE_KRONIAM = KronIAMMock().install(monkeypatch)
    token = issue_token(roles=roles)

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("INTERNAL_API_KEYS", INTERNAL_KEYS)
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


def _response(status_code: int, body) -> MagicMock:
    resp = MagicMock(status_code=status_code, content=b"x", text="")
    resp.json.return_value = body
    resp.headers = {}
    return resp


def _legacy_authored_course(user_ref: str, payload: dict) -> dict:
    """Curso de autoría propia anterior al Ciclo 5: ya no se crea por API (los instructores usan el catálogo),
    pero los que existen siguen funcionando como práctica. Se inserta directo en la base, con opciones barajadas."""
    import app.db.session as session_mod
    from app.repositories.levels_repo import LevelsRepository
    from app.schemas.level import CourseCreateIn
    from app.services.question_bank import shuffle_question

    data = CourseCreateIn.model_validate(payload)
    data = data.model_copy(
        update={
            "levels": [
                lvl.model_copy(update={"questions": [shuffle_question(q) for q in lvl.questions]}) for lvl in data.levels
            ]
        }
    )
    with session_mod.SessionLocal() as db:
        course = LevelsRepository.create_course(db, user_ref, data, generation_metadata={"source": "authoring"})
        levels = sorted(course.levels, key=lambda lvl: lvl.order_index)
        return {"course_id": course.id, "title": course.title, "levels": [{"id": lvl.id} for lvl in levels]}


def _serve_curriculum(blueprint: dict | None):
    """Simula `GET /api/v1/curriculum/courses/{id}`: el blueprint guardado del estudiante (o 404)."""

    async def _get(self, url, **kwargs):
        if "/api/v1/curriculum/courses/" in str(url) and blueprint and str(url).endswith(blueprint["course_id"]):
            return _response(200, blueprint)
        return _response(404, {"detail": "Curso no encontrado"})

    return patch("httpx.AsyncClient.get", new=_get)


GENERATE_URL = "/api/v1/evaluation/internal/questions/generate"


def _evaluation_writes_questions(per_level: int = 10, fallback_titles: tuple[str, ...] = ()) -> AsyncMock:
    """Simula evaluation escribiendo `per_level` preguntas por nivel; los títulos que contienen algo de
    `fallback_titles` reciben `source=fallback` (sin modelo). El resto de POST internos responde 201."""

    async def _post(url, **kwargs):
        if not str(url).endswith(GENERATE_URL):
            return _response(201, {})
        body = kwargs["json"]
        if any(part in body["level_title"] for part in fallback_titles):
            return _response(200, {"topic": body["topic"], "source": "fallback", "questions": []})
        questions = [
            {
                "question": f"{body['level_title']} — caso {i + 1}: ¿qué decisión corresponde?",
                "options": [f"Opción {i}-{j}" for j in range(4)],
                "correct_index": i % 4,
                "explanation": f"La opción {i}-{i % 4} cumple el objetivo {body['learning_objectives'][0]}.",
            }
            for i in range(per_level)
        ]
        return _response(200, {"topic": body["topic"], "source": "llm", "questions": questions})

    return AsyncMock(side_effect=_post)


def _finance_blueprint() -> dict:
    return {
        "course_id": "bp-fin-1",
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


def test_legacy_authored_courses_are_practice_and_award_nothing(tmp_path, monkeypatch):
    """Ciclo 0: un curso de autoría propia se aprueba pero no da puntos ni certificado (Ciclo 5: ya no se crean)."""
    app, token = _build_test_app(tmp_path, monkeypatch, roles=["instructor"])
    headers = {"Authorization": f"Bearer {token}", "X-Trace-ID": "trace-lvl-1"}

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # Ciclo 5: los instructores crean cursos en el catálogo; la ruta de autoría propia se retiró
        sample = {"topic": "SQL", "title": "SQL práctico", "levels": [{"order_index": 1, "title": "SELECT"}]}
        assert client.post("/api/v1/levels/courses", headers=headers, json=sample).status_code in (404, 405)

        # Los cursos de autoría propia que ya existen siguen funcionando como práctica
        c1 = _legacy_authored_course(
            "user-88",
            {
                "topic": "Compiladores",
                "title": "Compiladores I",
                "levels": [
                    {
                        "order_index": 1,
                        "title": "Análisis Léxico",
                        "passing_threshold": 70.0,
                        "questions": [
                            {"prompt": "¿Qué produce el lexer?", "options": {"A": "Tokens", "B": "AST"}, "correct_option": "A"}
                        ],
                    }
                ],
            },
        )
        c2 = _legacy_authored_course(
            "user-88",
            {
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
        )

        c1_lvl_id = c1["levels"][0]["id"]
        c2_lvl_id = c2["levels"][0]["id"]

        # Preguntas públicas NO exponen la clave ni la explicación
        qs = client.get(f"/api/v1/levels/{c1_lvl_id}/questions", headers=headers).json()
        assert not {"correct_option", "explanation", "hint"} & set(qs[0])
        right = next(k for k, v in qs[0]["options"].items() if v == "Tokens")  # el servidor barajó las opciones

        # Aprobar un curso de autoría: progreso sí, puntos y certificado no
        outbound = AsyncMock()
        with patch("httpx.AsyncClient.post", new=outbound), patch(
            "app.services.evaluation.LevelEvaluationService.award_points", new=AsyncMock()
        ) as award:
            r_eval = client.post(
                "/api/v1/levels/evaluate",
                headers=headers,
                json={"level_id": c1_lvl_id, "answers": [{"question_id": qs[0]["id"], "selected_option": right}]},
            )
        body = r_eval.json()
        assert r_eval.status_code == 200
        assert body["passed"] is True and body["course_completed"] is True
        assert body["certifiable"] is False and body["certificate_code"] is None
        assert "curso de práctica" in body["feedback"]
        assert body["question_results"] == [{"question_id": qs[0]["id"], "correct": True, "explanation": ""}]
        award.assert_not_called()
        outbound.assert_not_called()

        # Bug fix check: Curso 2 nivel 1 debe seguir DESBLOQUEADO tras completar Curso 1
        trees = client.get("/api/v1/levels/me", headers=headers).json()
        c2_tree = next(t for t in trees if t["course_id"] == c2["course_id"])
        assert c2_tree["levels"][0]["id"] == c2_lvl_id
        assert c2_tree["levels"][0]["state"] == "available"
        c1_tree = next(t for t in trees if t["course_id"] == c1["course_id"])
        assert c1_tree["levels"][0]["state"] == "passed" and c1_tree["completed"] is True
        assert c1_tree["source"] == "authoring" and c1_tree["certifiable"] is False
        assert c1_tree["certificate_code"] is None

        # Resumen para otros servicios: solo conteos
        summary = client.get("/api/v1/levels/me/summary", headers=headers).json()
        assert summary == {
            "schema_version": "1.0.0", "user_ref": "user-88", "courses_total": 2, "courses_completed": 1,
            "levels_total": 2, "levels_passed": 1, "certificates": 0,
        }

        # La ruta de compatibilidad en español se retiró
        assert client.get("/api/v1/certificaciones", headers=headers).status_code == 404

        # Aprobación pedagógica interna: solo curriculum, con su clave propia
        approve = f"/api/v1/levels/internal/levels/{c2_lvl_id}/approve"
        approval = {"user_ref": "user-88", "reviewer_ref": "rev-1", "note": "Proyecto revisado"}
        assert client.post(approve, json=approval).status_code == 401
        denied = client.post(approve, json=approval, headers={"X-API-KEY": "profile:profile-secret"})
        assert denied.status_code == 403 and denied.json()["detail"]["code"] == "service_forbidden"
        assert denied.json()["error_code"] == "forbidden"  # sobre estándar ErrorResponse
        other_user = client.post(approve, json={"user_ref": "user-77"}, headers={"X-API-KEY": "curriculum:curriculum-secret"})
        assert other_user.status_code == 404 and other_user.json()["detail"]["code"] == "level_not_found"
        ok = client.post(approve, json=approval, headers={"X-API-KEY": "curriculum:curriculum-secret"})
        assert ok.status_code == 200
        assert ok.json() == {"level_id": c2_lvl_id, "user_ref": "user-88", "next_level_id": None}
        again = client.post(approve, json=approval, headers={"X-API-KEY": "curriculum:curriculum-secret"})
        assert again.status_code == 200  # idempotente
        approved_tree = next(t for t in client.get("/api/v1/levels/me", headers=headers).json() if t["course_id"] == c2["course_id"])
        assert approved_tree["levels"][0]["state"] == "passed"
        metrics = client.get("/metrics").text
        assert 'kronlearn_learning_paths_level_approvals_total{service="curriculum"} 2' in metrics
        assert "user-88" not in metrics

        # ARCO: profile exporta y suprime cursos personalizados y progreso; el catálogo compartido queda
        import app.db.session as session_mod
        from app.models.level import Course

        with session_mod.SessionLocal() as db:
            db.add(Course(user_ref="user-88", topic="Catálogo", title="Curso semilla", is_catalog_seed=True))
            db.commit()

        privacy = "/api/v1/levels/internal/privacy"
        internal = {"X-API-KEY": "profile:profile-secret"}
        assert client.get(f"{privacy}/export/user-88", headers=headers).status_code == 401
        exported = client.get(f"{privacy}/export/user-88", headers=internal).json()
        assert exported["service"] == "learning-paths"
        assert {c["title"] for c in exported["courses"]} == {"Compiladores I", c2_tree["title"]}
        assert any(p["passed"] for p in exported["level_progress"])
        assert exported["course_completions"] == []

        erased = client.delete(f"{privacy}/erasure/user-88", headers=internal).json()["deleted"]
        assert erased["courses"] == 2 and erased["course_levels"] == 2 and erased["level_questions"] >= 2
        assert erased["user_level_progress"] >= 1 and erased["user_course_completions"] == 0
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

    app, token = _build_test_app(tmp_path, monkeypatch, roles=["admin"])
    importlib.reload(sec_mod)
    importlib.reload(levels_mod)
    importlib.reload(main_mod)
    app = main_mod.app
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        course = _legacy_authored_course(
            "user-88",
            {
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
        )

        lvl1_id = course["levels"][0]["id"]
        lvl2_id = course["levels"][1]["id"]

        # Nivel 2 bloqueado no permite leer preguntas ni evaluar
        locked = client.get(f"/api/v1/levels/{lvl2_id}/questions", headers=headers)
        assert locked.status_code == 403 and locked.json()["detail"]["code"] == "level_locked"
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
        assert dup_resp.json()["detail"]["code"] == "duplicate_answer"

        # Respuestas a preguntas de otro nivel se rechazan en vez de ignorarse
        foreign = client.post(
            "/api/v1/levels/evaluate",
            headers=headers,
            json={"level_id": lvl1_id, "answers": [{"question_id": "q-de-otro-nivel", "selected_option": "A"}]},
        )
        assert foreign.status_code == 422 and foreign.json()["detail"]["code"] == "unknown_question"

        # Enfriamiento: 3 intentos por hora y nivel; el cuarto devuelve 429 con Retry-After
        wrong = {"level_id": lvl1_id, "answers": [{"question_id": qs1[0]["id"], "selected_option": "Z"}]}
        for _ in range(3):
            assert client.post("/api/v1/levels/evaluate", headers=headers, json=wrong).status_code == 200
        cooldown = client.post("/api/v1/levels/evaluate", headers=headers, json=wrong)
        assert cooldown.status_code == 429
        assert cooldown.json()["detail"]["code"] == "attempt_cooldown"
        assert int(cooldown.headers["Retry-After"]) > 0


def test_materialize_by_course_id_from_curriculum_is_idempotent_and_keeps_identity(tmp_path, monkeypatch):
    """Ciclo 2: el blueprint se pide a curriculum en el servidor, el curso conserva su id y no se duplica."""
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}
    blueprint = _finance_blueprint()
    synced = AsyncMock(return_value=_response(201, {}))

    with TestClient(app) as client, _serve_curriculum(blueprint), patch("httpx.AsyncClient.post", new=synced):
        # El navegador ya no puede enviar el blueprint: solo el id
        assert client.post("/api/v1/levels/courses/materialize", headers=headers, json=blueprint).status_code == 422
        missing = client.post("/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "no-existe"})
        assert missing.status_code == 404 and missing.json()["detail"]["code"] == "blueprint_not_found"

        mat = client.post("/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "bp-fin-1"})
        assert mat.status_code == 201
        tree = mat.json()
        assert tree["course_id"] == "bp-fin-1" and tree["source"] == "blueprint"
        assert len(tree["levels"]) == 10
        assert [lvl["order_index"] for lvl in tree["levels"]] == list(range(1, 11))

        again = client.post("/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "bp-fin-1"})
        assert again.status_code == 200 and again.json()["course_id"] == "bp-fin-1"

        qs = client.get(f"/api/v1/levels/{tree['levels'][0]['id']}/questions", headers=headers).json()
        assert len(qs) == 10
        for q in qs:
            assert not {"correct_option", "explanation", "hint"} & set(q)
            assert set(q["options"].keys()) == {"A", "B", "C", "D"}

    # Actividades enviadas con la clave levels: y el contrato de activities; el curso queda sincronizado
    paths = [call.args[0] for call in synced.await_args_list]
    assert any(p.endswith("/api/v1/activities/batch") for p in paths)
    assert all(call.kwargs["headers"]["X-API-KEY"] == "levels:levels-secret" for call in synced.await_args_list)

    import app.db.session as session_mod
    from app.models.level import Course, LevelQuestion

    with session_mod.SessionLocal() as db:
        course = db.query(Course).one()
        assert course.sync_status == "synced" and "pending_sync" not in course.generation_metadata
        assert course.learning_outcomes == ["Dominar presupuesto personal", "Construir un fondo de emergencia"]
        keys = [q.correct_option for q in db.query(LevelQuestion).all()]
        assert len(keys) == 100 and len(set(keys)) > 1
        assert all(q.explanation.strip() for q in db.query(LevelQuestion).all())


def test_activity_sync_failure_is_visible_and_retried_by_ops(tmp_path, monkeypatch):
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}
    down = AsyncMock(return_value=_response(503, {}))

    with TestClient(app) as client, _serve_curriculum(_finance_blueprint()):
        with patch("httpx.AsyncClient.post", new=down):
            assert client.post(
                "/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "bp-fin-1"}
            ).status_code == 201
        import app.db.session as session_mod
        from app.models.level import Course

        with session_mod.SessionLocal() as db:
            course = db.query(Course).one()
            assert course.sync_status == "failed" and course.generation_metadata["pending_sync"]["activities"]

        retry = "/api/v1/levels/internal/sync/retry"
        assert client.post(retry, headers={"X-API-KEY": "curriculum:curriculum-secret"}).status_code == 403
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=_response(201, {}))):
            done = client.post(retry, headers={"X-API-KEY": "ops:ops-secret"})
        assert done.status_code == 200 and done.json() == {"attempted": 1, "synced": 1, "failed": 0}
        with session_mod.SessionLocal() as db:
            assert db.query(Course).one().sync_status == "synced"
        assert 'kronlearn_learning_paths_activity_syncs_total{outcome="failed"}' in client.get("/metrics").text


def test_reads_never_write_and_old_courses_are_completed_once(tmp_path, monkeypatch):
    """Ciclo 2: leer el árbol o las preguntas no expande cursos; el script de completado lo hace una vez."""
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}

    import app.db.session as session_mod
    from app.models.level import Course, CourseLevel, LevelQuestion

    with session_mod.SessionLocal() as db:
        old = Course(user_ref="user-88", topic="SQL", title="Curso antiguo", generation_metadata={"source": "blueprint"})
        for n in (1, 2, 3):
            level = CourseLevel(order_index=n, title=f"Nivel {n}", rubric_id="rub-1")
            level.questions.append(LevelQuestion(prompt=f"P{n}", options={"A": "a", "B": "b", "C": "c"}, correct_option="A", explanation=""))
            old.levels.append(level)
        db.add(old)
        db.commit()
        first_level = next(lvl.id for lvl in old.levels if lvl.order_index == 1)

    with TestClient(app) as client:
        for _ in range(2):
            assert len(client.get("/api/v1/levels/me", headers=headers).json()[0]["levels"]) == 3
        assert len(client.get(f"/api/v1/levels/{first_level}/questions", headers=headers).json()) == 1
    with session_mod.SessionLocal() as db:
        assert db.query(CourseLevel).count() == 3 and db.query(LevelQuestion).count() == 3

    from app.scripts.complete_courses import main as complete_courses

    assert complete_courses() == {"courses": 1, "completed": 1}
    assert complete_courses() == {"courses": 1, "completed": 0}  # idempotente
    with session_mod.SessionLocal() as db:
        levels = db.query(CourseLevel).all()
        assert sorted(lvl.order_index for lvl in levels) == list(range(1, 11))
        assert all(len(lvl.questions) == 10 for lvl in levels)


def test_blueprint_course_certifies_only_with_objective_policy(tmp_path, monkeypatch):
    """Certifica un curso materializado con 10 × 10, todo aprobado y promedio ≥ 70 %; los intentos quedan en historial."""
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}

    import app.db.session as session_mod
    from app.models.level import LevelAttempt, LevelQuestion
    from app.services.evaluation import LevelEvaluationService

    issue = AsyncMock(return_value="CERT-2026-FIN")
    award = AsyncMock()
    monkeypatch.setattr(LevelEvaluationService, "issue_certificate", issue)
    monkeypatch.setattr(LevelEvaluationService, "award_points", award)
    outbound = _evaluation_writes_questions()

    with TestClient(app) as client, _serve_curriculum(_finance_blueprint()), patch("httpx.AsyncClient.post", new=outbound):
        levels = client.post(
            "/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "bp-fin-1"}
        ).json()["levels"]
        assert len(levels) == 10

        last = None
        for lvl in levels:
            with session_mod.SessionLocal() as db:
                key = {q.id: q.correct_option for q in db.query(LevelQuestion).filter(LevelQuestion.level_id == lvl["id"])}
            last = client.post(
                "/api/v1/levels/evaluate",
                headers=headers,
                json={"level_id": lvl["id"], "answers": [{"question_id": qid, "selected_option": k} for qid, k in key.items()]},
            )
            assert last.status_code == 200 and last.json()["certifiable"] is True

        tree = client.get("/api/v1/levels/me", headers=headers).json()[0]
        exported = client.get(
            "/api/v1/levels/internal/privacy/export/user-88", headers={"X-API-KEY": "profile:profile-secret"}
        ).json()

    body = last.json()
    assert body["course_completed"] is True
    assert body["certificate_code"] == "CERT-2026-FIN"
    assert tree["certificate_code"] == "CERT-2026-FIN" and tree["completed_at"]
    assert issue.await_args.args[2] == 100.0
    assert award.await_count == 11  # 10 niveles + 1 bono de curso
    assert not any("evaluate-rubric" in str(call) for call in outbound.call_args_list)
    assert all(r["correct"] and r["explanation"] for r in body["question_results"])
    with session_mod.SessionLocal() as db:
        assert db.query(LevelAttempt).count() == 10
    assert len(exported["level_attempts"]) == 10


def test_provider_exposes_registered_routes_with_shared_models(tmp_path, monkeypatch):
    """Contrato: cada ruta de LEARNING_PATHS_ENDPOINTS existe con su método y el modelo compartido."""
    from kronlearn_shared.contracts import LEARNING_PATHS_ENDPOINTS

    app, _ = _build_test_app(tmp_path, monkeypatch)
    expected = {
        "me": "CourseTreeContract",
        "summary_me": "LearningProgressSummaryContract",
        "approve_level": "LevelApprovalResultContract",
    }
    assert set(expected) == set(LEARNING_PATHS_ENDPOINTS)
    paths = app.openapi()["paths"]
    for name, (method, path) in LEARNING_PATHS_ENDPOINTS.items():
        operation = paths.get(path, {}).get(method.lower())
        assert operation is not None, f"learning-paths no expone {method} {path}"
        schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
        ref = schema.get("$ref") or schema.get("items", {}).get("$ref", "")
        assert ref.rsplit("/", 1)[-1] == expected[name]
    assert "/api/v1/certificaciones" not in paths
    assert not any("generate-next" in p for p in paths)



def test_materialize_uses_questions_written_by_evaluation(tmp_path, monkeypatch):
    """Ciclo 3: cada nivel pide sus preguntas a evaluation con la identidad levels: y sin datos del estudiante."""
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}
    outbound = _evaluation_writes_questions()

    with TestClient(app) as client, _serve_curriculum(_finance_blueprint()), patch("httpx.AsyncClient.post", new=outbound):
        tree = client.post("/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "bp-fin-1"}).json()
        assert tree["question_source"] == "llm" and tree["certifiable"] is True
        qs = client.get(f"/api/v1/levels/{tree['levels'][0]['id']}/questions", headers=headers).json()

    calls = [c for c in outbound.await_args_list if str(c.args[0]).endswith(GENERATE_URL)]
    assert len(calls) == 10
    for call in calls:
        assert call.kwargs["headers"]["X-API-KEY"] == "levels:levels-secret"
        assert "Authorization" not in call.kwargs["headers"]
        assert set(call.kwargs["json"]) == {
            "topic", "level_title", "learning_objectives", "prior_knowledge_level", "language", "question_count"
        }
        assert call.kwargs["json"]["question_count"] == 10
    assert len(qs) == 10 and all("caso" in q["prompt"] for q in qs)

    import app.db.session as session_mod
    from app.models.level import Course, LevelQuestion

    with session_mod.SessionLocal() as db:
        meta = db.query(Course).one().generation_metadata
        assert meta["question_source"] == "llm" and set(meta["question_sources"].values()) == {"llm"}
        stored = db.query(LevelQuestion).all()
        assert len(stored) == 100 and all(q.explanation.strip() for q in stored)
        # La clave se baraja: el índice que propuso el modelo no fija la letra correcta
        assert len({q.correct_option for q in stored}) > 1


def test_template_only_course_is_practice_and_partial_levels_are_mixed(tmp_path, monkeypatch):
    """D4: si evaluation no escribe ninguna pregunta el curso es de práctica; si escribe algunas, se completa."""
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}

    down = _evaluation_writes_questions(fallback_titles=(":",))  # todos los títulos llevan ":"
    with TestClient(app) as client, _serve_curriculum(_finance_blueprint()), patch("httpx.AsyncClient.post", new=down):
        tree = client.post("/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "bp-fin-1"}).json()
        assert tree["question_source"] == "template" and tree["certifiable"] is False
        level = tree["levels"][0]
        import app.db.session as session_mod
        from app.models.level import LevelQuestion

        with session_mod.SessionLocal() as db:
            key = {q.id: q.correct_option for q in db.query(LevelQuestion).filter(LevelQuestion.level_id == level["id"])}
        assert len(key) == 10
        result = client.post(
            "/api/v1/levels/evaluate",
            headers=headers,
            json={"level_id": level["id"], "answers": [{"question_id": k, "selected_option": v} for k, v in key.items()]},
        ).json()
        assert result["certifiable"] is False and "respaldo" in result["feedback"]


def test_partial_generation_marks_level_as_mixed(tmp_path, monkeypatch):
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}
    few = _evaluation_writes_questions(per_level=4)

    with TestClient(app) as client, _serve_curriculum(_finance_blueprint()), patch("httpx.AsyncClient.post", new=few):
        tree = client.post("/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "bp-fin-1"}).json()
        assert tree["question_source"] == "mixed" and tree["certifiable"] is True
        qs = client.get(f"/api/v1/levels/{tree['levels'][0]['id']}/questions", headers=headers).json()
    assert len(qs) == 10 and sum("caso" in q["prompt"] for q in qs) == 4


def test_generated_questions_are_converted_only_when_well_formed():
    from kronlearn_shared.contracts import GeneratedQuestionContract

    from app.services.question_bank import build_level_questions
    from app.services.question_generation import merge_questions, seed_from_generated

    three = GeneratedQuestionContract(question="¿Tres opciones?", options=["a", "b", "c"], correct_index=1, explanation="Por b.")
    assert seed_from_generated(three) is None
    four = GeneratedQuestionContract(
        question="¿Cuatro opciones?", options=["a", "b", "c", "d"], correct_index=3, explanation="Porque d."
    )
    seed = seed_from_generated(four)
    assert set(seed.options) == {"A", "B", "C", "D"} and seed.options[seed.correct_option] == "d"

    templates = build_level_questions("SQL", "Consultas", ["Leer filas"])
    merged, source = merge_questions([seed, seed], templates)
    assert source == "mixed" and len(merged) == 10 and merged[0] is seed
    assert len({q.prompt for q in merged}) == 10
    assert merge_questions([], templates)[1] == "template"


def test_generation_budget_falls_back_without_blocking(tmp_path, monkeypatch):
    """Si evaluation no responde dentro del presupuesto, los niveles se crean con plantillas y se marcan."""
    import asyncio

    monkeypatch.setenv("QUESTION_GENERATION_BUDGET_SECONDS", "0.05")
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}

    async def _slow(url, **kwargs):
        if str(url).endswith(GENERATE_URL):
            await asyncio.sleep(5)
        return _response(201, {})

    with TestClient(app) as client, _serve_curriculum(_finance_blueprint()), patch(
        "httpx.AsyncClient.post", new=AsyncMock(side_effect=_slow)
    ):
        tree = client.post("/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "bp-fin-1"}).json()
    assert tree["question_source"] == "template" and len(tree["levels"]) == 10


def test_ops_regenerates_backup_questions_without_touching_attempted_levels(tmp_path, monkeypatch):
    """Pendiente del Ciclo 3: cuando evaluation vuelve, ops regenera los niveles de respaldo que nadie rindió."""
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}
    regen = "/api/v1/levels/internal/questions/regenerate"

    import app.db.session as session_mod
    from app.models.level import LevelAttempt, LevelQuestion

    down = _evaluation_writes_questions(fallback_titles=(":",))  # sin modelo: todo queda de respaldo
    with TestClient(app) as client, _serve_curriculum(_finance_blueprint()), patch("httpx.AsyncClient.post", new=down):
        tree = client.post("/api/v1/levels/courses/materialize", headers=headers, json={"course_id": "bp-fin-1"}).json()
        assert tree["question_source"] == "template" and tree["certifiable"] is False
        first, second = tree["levels"][0]["id"], tree["levels"][1]["id"]
        qs = client.get(f"/api/v1/levels/{first}/questions", headers=headers).json()
        wrong = [{"question_id": q["id"], "selected_option": "Z"} for q in qs]
        assert client.post("/api/v1/levels/evaluate", headers=headers, json={"level_id": first, "answers": wrong}).status_code == 200
        with session_mod.SessionLocal() as db:
            before = {q.id: q.prompt for q in db.query(LevelQuestion).filter(LevelQuestion.level_id == first)}

    with TestClient(app) as client, patch("httpx.AsyncClient.post", new=_evaluation_writes_questions()):
        assert client.post(regen).status_code == 401
        assert client.post(regen, headers={"X-API-KEY": "levels:levels-secret"}).status_code == 403
        result = client.post(regen, headers={"X-API-KEY": "ops:ops-secret"}).json()
        assert result == {
            "courses": 1,
            "levels_regenerated": 9,
            "levels_kept_attempted": 1,
            "levels_still_template": 1,
            "courses_now_certifiable": 1,
        }
        tree = client.get("/api/v1/levels/me", headers=headers).json()[0]
        assert tree["question_source"] == "mixed" and tree["certifiable"] is True

        with session_mod.SessionLocal() as db:
            # El nivel ya rendido conserva las preguntas con las que se corrigió su intento
            assert {q.id: q.prompt for q in db.query(LevelQuestion).filter(LevelQuestion.level_id == first)} == before
            assert db.query(LevelAttempt).count() == 1
            regenerated = db.query(LevelQuestion).filter(LevelQuestion.level_id == second).all()
            assert len(regenerated) == 10 and all("caso" in q.prompt for q in regenerated)

        # Idempotente: lo ya regenerado no se vuelve a pedir
        again = client.post(regen, headers={"X-API-KEY": "ops:ops-secret"}).json()
        assert again["levels_regenerated"] == 0 and again["levels_kept_attempted"] == 1
        assert "kronlearn_learning_paths_question_regenerations_total" in client.get("/metrics").text


def test_internal_ops_endpoint_accepts_kroniam_service_ops_and_rejects_others(tmp_path, monkeypatch):
    app, human_token = _build_test_app(tmp_path, monkeypatch)
    assert _ACTIVE_KRONIAM is not None
    ops_token = _ACTIVE_KRONIAM.issue_service_token("ops")
    levels_token = _ACTIVE_KRONIAM.issue_service_token("levels")
    human_spoof = _ACTIVE_KRONIAM.issue_token("human-ops", roles=["service.ops"])

    with TestClient(app) as client:
        url = "/api/v1/levels/internal/sync/retry"
        assert client.post(url, headers={"Authorization": f"Bearer {ops_token}"}).status_code == 200
        assert client.post(url, headers={"Authorization": f"Bearer {levels_token}"}).status_code == 403
        assert client.post(url, headers={"Authorization": f"Bearer {human_token}"}).status_code == 401
        assert client.post(url, headers={"Authorization": f"Bearer {human_spoof}"}).status_code == 401
        # Un token de servicio no puede llamar a rutas de estudiante.
        assert client.get("/api/v1/levels/me", headers={"Authorization": f"Bearer {ops_token}"}).status_code == 401
