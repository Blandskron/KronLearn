"""Catálogo de instructores (auditoría learning-paths, Ciclo 5): publicación por versiones, inscripción que
materializa la versión vigente y certificado con revisión del instructor."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from kronlearn_shared.contracts import NotificationSendContract
from kronlearn_shared.contracts.testing import assert_matches_contract
from test_levels_unified import _build_test_app, _make_rsa_and_token, _response

CATALOG = "/api/v1/levels/catalog"
AUTHORING = f"{CATALOG}/authoring"


def _level(title: str, questions: int = 10) -> dict:
    return {
        "title": title,
        "learning_objectives": [f"Dominar {title}"],
        "passing_threshold": 70.0,
        "questions": [
            {
                "prompt": f"{title}: ¿cuál es la opción {i}?",
                "options": {"A": f"Correcta {i}", "B": f"Distractor {i}", "C": "", "D": ""},
                "correct_option": "A",
                "explanation": f"La opción correcta {i} cumple el objetivo.",
            }
            for i in range(questions)
        ],
    }


def _draft(title: str, levels: list[dict]) -> dict:
    return {"topic": "SQL", "title": title, "description": "Consultas desde cero", "levels": levels}


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _notices(outbound: AsyncMock) -> list[dict]:
    """Avisos enviados a notifications-service, validados contra el contrato compartido."""
    sent = [c.kwargs["json"] for c in outbound.await_args_list if str(c.args[0]).endswith("/api/v1/notifications/send")]
    for notice in sent:
        assert_matches_contract(NotificationSendContract, notice)
    return sent


def _answers(level_id: str) -> list[dict]:
    """Respuestas correctas leídas de la base (la clave nunca viaja al estudiante)."""
    import app.db.session as session_mod
    from app.models.level import LevelQuestion

    with session_mod.SessionLocal() as db:
        return [
            {"question_id": q.id, "selected_option": q.correct_option}
            for q in db.query(LevelQuestion).filter(LevelQuestion.level_id == level_id)
        ]


def test_author_publishes_versions_and_enrolled_students_keep_theirs(tmp_path, monkeypatch):
    app, student = _build_test_app(tmp_path, monkeypatch)  # user-88, sin roles
    _, author = _make_rsa_and_token(user_ref="inst-1", username="Ada", roles=["instructor"])
    _, other_author = _make_rsa_and_token(user_ref="inst-2", username="Linus", roles=["instructor"])
    _, student2 = _make_rsa_and_token(user_ref="user-90", username="Alan")

    outbound = AsyncMock(return_value=_response(201, {}))
    with TestClient(app) as client, patch("httpx.AsyncClient.post", new=outbound):
        # Solo autores escriben en el catálogo
        denied = client.post(AUTHORING, headers=_bearer(student), json=_draft("SQL práctico", []))
        assert denied.status_code == 403 and denied.json()["detail"]["code"] == "authoring_forbidden"

        # El borrador se guarda a medio escribir y explica qué falta para publicar
        draft = client.post(AUTHORING, headers=_bearer(author), json=_draft("SQL práctico", [_level("SELECT", 3)]))
        assert draft.status_code == 201
        draft = draft.json()
        assert draft["status"] == "draft" and draft["published_version"] is None
        assert draft["publish_issues"] == ["Lección 1: tiene 3 preguntas y necesita al menos 10."]
        cid = draft["id"]
        refused = client.post(f"{AUTHORING}/{cid}/publish", headers=_bearer(author))
        assert refused.status_code == 422 and refused.json()["detail"]["code"] == "catalog_not_publishable"
        assert client.get(CATALOG, headers=_bearer(student)).json() == []

        # Varios niveles, clave elegida por el autor y opciones vacías que se descartan
        body = _draft("SQL práctico", [_level("SELECT"), _level("WHERE")])
        body["levels"][0]["content_markdown"] = "# SELECT\n\nSELECT lee filas de una tabla."
        body["levels"][0]["estimated_minutes"] = 35
        updated = client.put(f"{AUTHORING}/{cid}", headers=_bearer(author), json=body).json()
        assert updated["publish_issues"] == [] and updated["certifiable_when_published"] is False
        assert updated["levels"][0]["questions"][0]["correct_option"] == "A"  # el autor ve su clave
        v1 = client.post(f"{AUTHORING}/{cid}/publish", headers=_bearer(author)).json()
        assert v1["status"] == "published" and v1["published_version"] == 1 and not v1["has_unpublished_changes"]

        # Un estudiante ve el curso (sin preguntas) y se inscribe una sola vez
        listed = client.get(CATALOG, headers=_bearer(student)).json()
        assert [(c["title"], c["version"], c["levels"], c["enrolled"]) for c in listed] == [
            ("SQL práctico", 1, ["SELECT", "WHERE"], False)
        ]
        assert "questions" not in listed[0]
        enrolled = client.post(f"{CATALOG}/{cid}/enroll", headers=_bearer(student))
        assert enrolled.status_code == 201
        tree = enrolled.json()
        assert tree["source"] == "catalog" and tree["certifiable"] is False  # 2 lecciones < 10 (D3)
        # La lectura de cada lección llega a activities (la del autor o, si no escribió, sus objetivos)
        batches = [c for c in outbound.await_args_list if str(c.args[0]).endswith("/api/v1/activities/batch")]
        assert len(batches) == 1
        sent = batches[0].kwargs["json"]
        assert sent["course_id"] == tree["course_id"]
        assert [a["title"] for a in sent["activities"]] == ["Lección 1: SELECT", "Lección 2: WHERE"]
        assert sent["activities"][0]["content_markdown"] == "# SELECT\n\nSELECT lee filas de una tabla."
        assert sent["activities"][0]["estimated_minutes"] == 35
        assert "Dominar WHERE" in sent["activities"][1]["content_markdown"]
        assert batches[0].kwargs["headers"]["X-API-KEY"] == "levels:levels-secret"
        again = client.post(f"{CATALOG}/{cid}/enroll", headers=_bearer(student))
        assert again.status_code == 200 and again.json()["course_id"] == tree["course_id"]
        assert len([c for c in outbound.await_args_list if str(c.args[0]).endswith("/api/v1/activities/batch")]) == 1
        assert client.get(CATALOG, headers=_bearer(student)).json()[0]["course_id"] == tree["course_id"]

        level1 = tree["levels"][0]["id"]
        qs = client.get(f"/api/v1/levels/{level1}/questions", headers=_bearer(student)).json()
        assert len(qs) == 10 and all(set(q["options"]) == {"A", "B"} for q in qs)
        assert not {"correct_option", "explanation"} & set(qs[0])
        result = client.post(
            "/api/v1/levels/evaluate", headers=_bearer(student), json={"level_id": level1, "answers": _answers(level1)}
        ).json()
        assert result["passed"] is True and "curso del catálogo tiene menos de 10 lecciones" in result["feedback"]

        # El autor edita y publica v2: el inscrito conserva su copia, su progreso y sus intentos
        body["levels"][0] = {**_level("SELECT avanzado"), "passing_threshold": 90.0}
        changed = client.put(f"{AUTHORING}/{cid}", headers=_bearer(author), json=body).json()
        assert changed["has_unpublished_changes"] is True and changed["status"] == "published"
        v2 = client.post(f"{AUTHORING}/{cid}/publish", headers=_bearer(author)).json()
        assert [(v["version"], v["enrollments"]) for v in v2["versions"]] == [(1, 1), (2, 0)]
        mine = next(t for t in client.get("/api/v1/levels/me", headers=_bearer(student)).json() if t["course_id"] == tree["course_id"])
        assert mine["levels"][0]["title"] == "SELECT" and mine["levels"][0]["state"] == "passed"
        assert mine["levels"][0]["passing_threshold"] == 70.0
        import app.db.session as session_mod
        from app.models.level import LevelAttempt

        with session_mod.SessionLocal() as db:
            assert db.query(LevelAttempt).filter(LevelAttempt.user_ref == "user-88").count() == 1

        # Quien se inscribe ahora recibe la versión vigente
        tree2 = client.post(f"{CATALOG}/{cid}/enroll", headers=_bearer(student2)).json()
        assert tree2["levels"][0]["title"] == "SELECT avanzado" and tree2["levels"][0]["passing_threshold"] == 90.0

        # Otro autor no ve ni toca el curso
        assert client.get(f"{AUTHORING}/{cid}", headers=_bearer(other_author)).status_code == 404
        assert client.get(AUTHORING, headers=_bearer(other_author)).json() == []
        summary = client.get(AUTHORING, headers=_bearer(author)).json()
        assert [(s["title"], s["published_version"], s["enrollments_total"]) for s in summary] == [("SQL práctico", 2, 2)]

        # Archivar retira el curso del catálogo sin quitárselo a los inscritos; publicado no se borra
        assert client.post(f"{AUTHORING}/{cid}/archive", headers=_bearer(author)).json()["status"] == "archived"
        assert client.get(CATALOG, headers=_bearer(student)).json() == []
        _, newcomer = _make_rsa_and_token(user_ref="user-91")
        closed = client.post(f"{CATALOG}/{cid}/enroll", headers=_bearer(newcomer))
        assert closed.status_code == 409 and closed.json()["detail"]["code"] == "catalog_not_available"
        assert any(t["course_id"] == tree["course_id"] for t in client.get("/api/v1/levels/me", headers=_bearer(student)).json())
        assert client.delete(f"{AUTHORING}/{cid}", headers=_bearer(author)).status_code == 409

        # Volver a publicar sin cambios no crea otra versión
        back = client.post(f"{AUTHORING}/{cid}/publish", headers=_bearer(author)).json()
        assert back["status"] == "published" and back["published_version"] == 2 and len(back["versions"]) == 2

        # Un borrador que nunca se publicó sí se borra
        scratch = client.post(AUTHORING, headers=_bearer(author), json=_draft("Borrador", [])).json()
        assert client.delete(f"{AUTHORING}/{scratch['id']}", headers=_bearer(author)).status_code == 204

        metrics = client.get("/metrics").text
        assert 'kronlearn_learning_paths_catalog_publications_total{action="published"}' in metrics
        assert 'kronlearn_learning_paths_catalog_publications_total{action="archived"}' in metrics
        assert "kronlearn_learning_paths_catalog_enrollments_total" in metrics
        assert "user-88" not in metrics and "inst-1" not in metrics


def test_catalog_certificate_waits_for_the_instructor_review(tmp_path, monkeypatch):
    app, student = _build_test_app(tmp_path, monkeypatch)  # user-88 "Grace Hopper"
    _, author = _make_rsa_and_token(user_ref="inst-1", username="Ada", roles=["instructor"])
    _, other_author = _make_rsa_and_token(user_ref="inst-2", roles=["instructor"])
    issue = AsyncMock(return_value=None)
    monkeypatch.setattr("app.services.catalog.issue_certificate", issue)
    award = AsyncMock()
    monkeypatch.setattr("app.services.evaluation.LevelEvaluationService.award_points", award)

    outbound = AsyncMock(return_value=_response(201, {}))
    with TestClient(app) as client, patch("httpx.AsyncClient.post", new=outbound):
        levels = [_level(f"Lección {i}") for i in range(1, 11)]
        cid = client.post(AUTHORING, headers=_bearer(author), json=_draft("SQL certificable", levels)).json()["id"]
        published = client.post(f"{AUTHORING}/{cid}/publish", headers=_bearer(author)).json()
        assert published["certifiable_when_published"] is True
        tree = client.post(f"{CATALOG}/{cid}/enroll", headers=_bearer(student)).json()
        assert tree["certifiable"] is True

        for node in tree["levels"]:
            last = client.post(
                "/api/v1/levels/evaluate",
                headers=_bearer(student),
                json={"level_id": node["id"], "answers": _answers(node["id"])},
            ).json()
        assert last["course_completed"] is True and last["certificate_code"] is None
        assert last["certificate_review"] == "pending" and "revisión del instructor" in last["feedback"]
        issue.assert_not_awaited()  # Nada se emite sin la revisión
        # El autor recibe un aviso (sin el nombre ni el user_ref del estudiante) que lo lleva a sus revisiones
        [requested] = _notices(outbound)
        assert requested["user_ref"] == "inst-1" and requested["type"] == "certificate_review_requested"
        assert requested["payload"]["message"] == "Tienes un certificado por revisar en «SQL certificable»."
        assert not {"Grace Hopper", "user-88"} & set(map(str, requested["payload"].values()))
        assert outbound.await_args_list[-1].kwargs["headers"]["X-API-KEY"] == "levels:levels-secret"
        assert award.await_count == 11  # 10 niveles + bono del curso: el catálogo certificable da puntos

        mine = next(t for t in client.get("/api/v1/levels/me", headers=_bearer(student)).json() if t["source"] == "catalog")
        assert mine["certificate_review"] == "pending" and mine["certificate_code"] is None

        reviews = client.get(f"{CATALOG}/reviews", headers=_bearer(author)).json()
        assert [(r["student_name"], r["average_score"], r["status"]) for r in reviews] == [("Grace Hopper", 100.0, "pending")]
        rid = reviews[0]["id"]
        assert client.get(f"{CATALOG}/reviews", headers=_bearer(other_author)).json() == []
        assert client.get(f"{CATALOG}/reviews", headers=_bearer(student)).status_code == 403

        # Rechazar exige explicar qué mejorar; el estudiante ve el comentario
        short = client.post(f"{CATALOG}/reviews/{rid}/reject", headers=_bearer(author), json={"note": "no"})
        assert short.status_code == 422 and short.json()["detail"]["code"] == "review_note_required"
        rejected = client.post(
            f"{CATALOG}/reviews/{rid}/reject", headers=_bearer(author), json={"note": "Repasa la lección 3 y vuelve a rendirla"}
        ).json()
        assert rejected["status"] == "rejected"
        rejected_notice = _notices(outbound)[-1]
        assert rejected_notice["user_ref"] == "user-88" and rejected_notice["type"] == "certificate_review_decided"
        assert rejected_notice["payload"]["status"] == "rejected"
        assert rejected_notice["payload"]["message"] == (
            "El instructor pidió mejoras en «SQL certificable»: Repasa la lección 3 y vuelve a rendirla"
        )
        mine = next(t for t in client.get("/api/v1/levels/me", headers=_bearer(student)).json() if t["source"] == "catalog")
        assert mine["certificate_review"] == "rejected"
        assert mine["certificate_review_note"] == "Repasa la lección 3 y vuelve a rendirla"
        decided = client.post(f"{CATALOG}/reviews/{rid}/reject", headers=_bearer(author), json={"note": "otra vez no"})
        assert decided.status_code == 409

        # Tras repasar, volver a aprobar una lección reabre la revisión
        third = tree["levels"][2]["id"]
        again = client.post(
            "/api/v1/levels/evaluate", headers=_bearer(student), json={"level_id": third, "answers": _answers(third)}
        ).json()
        assert again["certificate_review"] == "pending"
        reopened = _notices(outbound)[-1]
        assert reopened["type"] == "certificate_review_requested"
        assert reopened["idempotency_key"] != requested["idempotency_key"]  # reabrir es un aviso nuevo
        notices_before_approval = len(_notices(outbound))

        # Solo el autor del curso aprueba; si certificates falla, la revisión sigue pendiente
        assert client.post(f"{CATALOG}/reviews/{rid}/approve", headers=_bearer(other_author), json={}).status_code == 404
        failed = client.post(f"{CATALOG}/reviews/{rid}/approve", headers=_bearer(author), json={})
        assert failed.status_code == 502 and failed.json()["detail"]["code"] == "certificate_issuer_failed"
        assert len(_notices(outbound)) == notices_before_approval  # sin certificado no hay aviso de aprobación
        issue.return_value = "CERT-CAT-1"
        approved = client.post(f"{CATALOG}/reviews/{rid}/approve", headers=_bearer(author), json={"note": "Buen trabajo"})
        assert approved.status_code == 200 and approved.json()["certificate_code"] == "CERT-CAT-1"
        approved_notice = _notices(outbound)[-1]
        assert approved_notice["user_ref"] == "user-88"
        assert approved_notice["payload"]["message"] == "Tu certificado de «SQL certificable» fue aprobado."
        assert approved_notice["payload"]["certificate_code"] == "CERT-CAT-1"
        args, kwargs = issue.await_args
        assert args[0] == "user-88" and args[1] == "Grace Hopper" and args[3] == 100.0
        assert "token" not in kwargs  # el instructor no actúa con el JWT del estudiante
        mine = next(t for t in client.get("/api/v1/levels/me", headers=_bearer(student)).json() if t["source"] == "catalog")
        assert mine["certificate_review"] == "approved" and mine["certificate_code"] == "CERT-CAT-1"

        # ARCO: el estudiante exporta y suprime inscripción y revisión; el autor se seudonimiza
        privacy = "/api/v1/levels/internal/privacy"
        internal = {"X-API-KEY": "profile:profile-secret"}
        exported = client.get(f"{privacy}/export/user-88", headers=internal).json()
        assert exported["catalog_enrollments"][0]["catalog_course_id"] == cid
        assert exported["certificate_reviews"][0]["certificate_code"] == "CERT-CAT-1"
        assert client.get(f"{privacy}/export/inst-1", headers=internal).json()["authored_catalog_courses"][0]["id"] == cid
        erased = client.delete(f"{privacy}/erasure/user-88", headers=internal).json()["deleted"]
        assert erased["catalog_enrollments"] == 1 and erased["certificate_reviews"] == 1 and erased["courses"] == 1
        author_erased = client.delete(f"{privacy}/erasure/inst-1", headers=internal).json()["deleted"]
        assert author_erased["catalog_courses_pseudonymized"] == 1
        import app.db.session as session_mod
        from app.models.level import CatalogCourse, CatalogCourseVersion

        with session_mod.SessionLocal() as db:
            assert db.get(CatalogCourse, cid).owner_ref == "erased"
            assert {v.published_by for v in db.query(CatalogCourseVersion)} == {"erased"}
        # El curso sigue en el catálogo para otros estudiantes
        _, newcomer = _make_rsa_and_token(user_ref="user-95")
        assert [c["id"] for c in client.get(CATALOG, headers=_bearer(newcomer)).json()] == [cid]


def test_publish_issues_explain_what_is_missing():
    from app.services.catalog import publish_issues

    assert publish_issues({}) == ["Agrega al menos una lección."]
    level = _level("SELECT")
    level["title"] = " "
    level["questions"][1]["correct_option"] = "C"  # la clave apunta a una opción vacía
    level["questions"][2]["prompt"] = level["questions"][3]["prompt"]
    issues = publish_issues({"levels": [level]})
    assert issues == [
        "Lección 1: escribe un título.",
        "Lección 1, pregunta 2: completa el enunciado y al menos dos opciones, y elige la respuesta correcta entre ellas.",
        "Lección 1, pregunta 4: repite el enunciado de otra pregunta.",
    ]


def test_catalog_lesson_reading_is_retried_when_activities_fails(tmp_path, monkeypatch):
    """Si activities no responde al inscribirse, el curso queda pendiente y ops lo reenvía sin el autor ni el JWT."""
    app, student = _build_test_app(tmp_path, monkeypatch)
    _, author = _make_rsa_and_token(user_ref="inst-1", roles=["instructor"])

    down = AsyncMock(return_value=_response(503, {"detail": "caído"}))
    with TestClient(app) as client, patch("httpx.AsyncClient.post", new=down):
        level = {**_level("SELECT"), "content_markdown": "# SELECT\n\nLectura del autor."}
        cid = client.post(AUTHORING, headers=_bearer(author), json=_draft("SQL práctico", [level])).json()["id"]
        client.post(f"{AUTHORING}/{cid}/publish", headers=_bearer(author))
        tree = client.post(f"{CATALOG}/{cid}/enroll", headers=_bearer(student))
        assert tree.status_code == 201  # la inscripción no depende de activities

    import app.db.session as session_mod
    from app.models.level import Course

    with session_mod.SessionLocal() as db:
        course = db.get(Course, tree.json()["course_id"])
        assert course.sync_status == "failed"
        assert course.generation_metadata["source"] == "catalog"

    up = AsyncMock(return_value=_response(201, {}))
    with TestClient(app) as client, patch("httpx.AsyncClient.post", new=up):
        result = client.post("/api/v1/levels/internal/sync/retry", headers={"X-API-KEY": "ops:ops-secret"}).json()
        assert result == {"attempted": 1, "synced": 1, "failed": 0}
        body = up.await_args_list[0].kwargs["json"]
        assert body["activities"][0]["content_markdown"] == "# SELECT\n\nLectura del autor."


def test_notification_failure_never_reverts_the_review(tmp_path, monkeypatch):
    """notifications caído: la revisión queda resuelta igual y el aviso solo se registra como no entregado."""
    app, student = _build_test_app(tmp_path, monkeypatch)
    _, author = _make_rsa_and_token(user_ref="inst-1", username="Ada", roles=["instructor"])
    monkeypatch.setattr("app.services.catalog.issue_certificate", AsyncMock(return_value="CERT-CAT-9"))
    monkeypatch.setattr("app.services.evaluation.LevelEvaluationService.award_points", AsyncMock())

    async def outbound(url, **kwargs):
        if str(url).endswith("/api/v1/notifications/send"):
            return _response(503, {})
        return _response(201, {})

    with TestClient(app) as client, patch("httpx.AsyncClient.post", new=AsyncMock(side_effect=outbound)) as calls:
        levels = [_level(f"Lección {i}") for i in range(1, 11)]
        cid = client.post(AUTHORING, headers=_bearer(author), json=_draft("SQL resiliente", levels)).json()["id"]
        client.post(f"{AUTHORING}/{cid}/publish", headers=_bearer(author))
        tree = client.post(f"{CATALOG}/{cid}/enroll", headers=_bearer(student)).json()
        for node in tree["levels"]:
            last = client.post(
                "/api/v1/levels/evaluate",
                headers=_bearer(student),
                json={"level_id": node["id"], "answers": _answers(node["id"])},
            )
        assert last.status_code == 200 and last.json()["certificate_review"] == "pending"
        rid = client.get(f"{CATALOG}/reviews", headers=_bearer(author)).json()[0]["id"]
        approved = client.post(f"{CATALOG}/reviews/{rid}/approve", headers=_bearer(author), json={})
        assert approved.status_code == 200 and approved.json()["status"] == "approved"
        # Con idempotency_key, send_notification reintenta (3 intentos por aviso) y luego desiste
        attempts = [c for c in calls.await_args_list if str(c.args[0]).endswith("/api/v1/notifications/send")]
        assert len(attempts) == 6
