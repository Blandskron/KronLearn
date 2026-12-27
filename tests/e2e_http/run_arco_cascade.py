"""E2E HTTP de la cascada ARCO: 10 servicios reales (uvicorn) sobre PostgreSQL (misma configuración que
``run_gamification_privacy.py``).

Siembra datos de dos usuarios por las APIs públicas e internas de coaching, activities, learning-paths,
notifications y gamification; exporta y suprime a uno desde profile y comprueba que no queda ninguna
fila suya en ninguna tabla con ``user_ref``, y que los datos del otro y el contenido compartido siguen.
"""

import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_gamification_privacy as base  # noqa: E402

EXTRA_ENV = {"LLM_PROVIDER": "deterministic"}
check, sql = base.check, base.sql


def main() -> None:
    import os

    os.environ.update(EXTRA_ENV)
    base.reset_db()
    kroniam = base.start_kroniam()
    for svc in ("gamification", "learner-profile", "challenges", "curriculum", "evaluation", "certificates",
                "coaching", "activities", "learning-paths", "notifications"):
        base.start(svc)

    url = {s: f"http://127.0.0.1:{p}/api/v1" for s, p in base.PORTS.items()}
    alice, bob = "e2e-alice", "e2e-bob"
    internal = {"X-API-KEY": "levels:lsecret"}

    def seed(user: str) -> dict:
        bearer = base.token(user)
        course = httpx.post(f"{url['learning-paths']}/levels/courses", headers=bearer, json={
            "topic": "Redes", "title": f"Redes de {user}",
            "levels": [{"order_index": 1, "title": "Capa física", "passing_threshold": 70.0,
                        "questions": [{"prompt": "¿Qué es un bit?", "options": {"A": "Unidad", "B": "Byte"},
                                       "correct_option": "A"}]}],
        })
        assert course.status_code == 201, course.text
        tree = course.json()
        r = httpx.post(f"{url['coaching']}/chat/init", headers=bearer, json={"topic": "Redes"})
        assert r.status_code == 200, r.text
        r = httpx.post(f"{url['coaching']}/chat/continue", headers=bearer, json={"message": "Me siento estresado"})
        assert r.status_code == 200, r.text
        r = httpx.post(f"{url['notifications']}/notifications/send", headers=internal,
                       json={"user_ref": user, "type": "course_designed", "payload": {"course": "Redes"}})
        assert r.status_code == 201, r.text
        r = httpx.post(f"{url['gamification']}/gamification/points/add-internal", headers=internal, json={
            "user_ref": user, "points": 50, "source": "level_passed", "reason": "Nivel", "idempotency_key": f"k-{user}"})
        assert r.status_code == 200, r.text
        return {"bearer": bearer, "course_id": tree["course_id"], "level_id": tree["levels"][0]["id"]}

    a, b = seed(alice), seed(bob)
    # Actividad del curso de bob (contenido compartido); alice registra progreso en ella.
    act = httpx.post(f"{url['activities']}/activities/", headers=internal, json={
        "level_id": b["level_id"], "course_id": b["course_id"], "topic": "Redes", "title": "Laboratorio de cableado",
        "kind": "practice", "instructions": "Arma un cable", "estimated_minutes": 10})
    assert act.status_code == 201, act.text
    act_id = act.json()["id"]
    for who in (a, b):
        r = httpx.post(f"{url['activities']}/activities/{act_id}/progress", headers=who["bearer"],
                       json={"progress_ratio": 40.0, "notes": "En curso"})
        assert r.status_code == 200, r.text

    # 1) Exportación con las 7 secciones de servicios
    exp = httpx.get(f"{url['learner-profile']}/privacy/export", headers=a["bearer"], timeout=30).json()
    services = exp["services"]
    check("export reúne los 7 servicios con exportación y ninguno falta",
          set(services) == {"gamification", "curriculum", "evaluation", "coaching", "activities", "learning-paths",
                            "notifications"} and exp["unavailable_services"] == [], f"{sorted(services)} {exp['unavailable_services']}")
    check("coaching exporta la conversación y el estado emocional",
          services["coaching"]["context"]["emotional_state"] == "estresado"
          and any("estresado" in t["content"] for t in services["coaching"]["conversation"]))
    check("activities exporta el progreso con el título de la actividad",
          services["activities"]["activity_progress"][0]["activity_title"] == "Laboratorio de cableado")
    check("learning-paths exporta el curso personalizado",
          [c["title"] for c in services["learning-paths"]["courses"]] == [f"Redes de {alice}"])
    check("notifications exporta los avisos", [n["type"] for n in services["notifications"]["notifications"]]
          == ["course_designed"])
    check("ninguna sección exporta datos de bob", bob not in str(services))

    # 2) Supresión en cascada en los 9 servicios
    r = httpx.delete(f"{url['learner-profile']}/privacy/me", headers=a["bearer"], timeout=30).json()
    check("DELETE /privacy/me queda erased en los 9 servicios",
          r["status"] == "erased" and len(r["services"]) == 9 and set(r["services"].values()) == {"erased"},
          str(r["services"]))
    tables = [t for (t,) in sql(
        "select table_name from information_schema.columns where table_schema='public' and column_name='user_ref' "
        "and table_name not in ('dsar_requests','consent_records','outbox_events') order by 1")]
    left = {t: sql(f"select count(*) from {t} where user_ref=%s", (alice,))[0][0] for t in tables}  # noqa: S608
    check(f"no quedan filas de alice en ninguna de las {len(tables)} tablas con user_ref",
          not any(left.values()), str({t: n for t, n in left.items() if n}))
    turns = sql("select count(*) from coaching_conversation_turns t join coaching_user_context c on c.id=t.context_id "
                "where c.user_ref=%s", (bob,))[0][0]
    bob_rows = {
        "courses": sql("select count(*) from courses where user_ref=%s", (bob,))[0][0],
        "coaching_turns": turns,
        "activity_progress": sql("select count(*) from user_activity_progress where user_ref=%s", (bob,))[0][0],
        "notifications": sql("select count(*) from notifications where user_ref=%s", (bob,))[0][0],
        "points": sql("select total_points from user_points where user_ref=%s", (bob,))[0][0],
    }
    check("los datos de bob siguen intactos",
          bob_rows["courses"] == 1 and bob_rows["coaching_turns"] >= 2 and bob_rows["activity_progress"] == 1
          and bob_rows["notifications"] == 1 and bob_rows["points"] == 50, str(bob_rows))
    check("la actividad compartida (del curso de bob) se conserva",
          sql("select count(*) from course_activities where id=%s", (act_id,))[0][0] == 1)
    dsar = sql("select request_type, status from dsar_requests where user_ref=%s order by requested_at", (alice,))
    check("los DSAR de exportación y supresión quedan completed",
          dsar == [("export", "completed"), ("delete", "completed")], str(dsar))

    # 3) Rutas internas: sin clave → 401; con token Bearer de usuario → 401
    for svc, path in (("coaching", "coaching"), ("activities", "activities"), ("learning-paths", "levels"),
                      ("notifications", "notifications")):
        r_no = httpx.get(f"{url[svc]}/{path}/internal/privacy/export/{bob}")
        r_bearer = httpx.get(f"{url[svc]}/{path}/internal/privacy/export/{bob}", headers=b["bearer"])
        check(f"{svc}: export interno exige X-API-KEY (sin clave y con Bearer → 401)",
              r_no.status_code == 401 and r_bearer.status_code == 401, f"{r_no.status_code}/{r_bearer.status_code}")

    check("KronIAM atendió solicitudes reales de introspección RFC 7662",
          kroniam.discovery_count >= 1 and kroniam.introspection_count >= 1,
          f"discovery={kroniam.discovery_count} introspect={kroniam.introspection_count}")

    for svc in list(base.procs):
        base.stop(svc)
    base.stop_kroniam()
    failed = [n for n, ok, _ in base.results if not ok]
    print(f"\n{len(base.results) - len(failed)}/{len(base.results)} verificaciones OK")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    try:
        main()
    finally:
        for p in base.procs.values():
            p.terminate()
        for f in base.log_files.values():
            f.close()
        base.stop_kroniam()
