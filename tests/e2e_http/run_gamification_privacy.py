"""E2E HTTP de gamificación y privacidad: servicios reales (uvicorn) sobre PostgreSQL + KronIAM (RFC 7662).

Uso (desde la raíz del repo, con las dependencias de los servicios instaladas):
    E2E_PG_HOST=localhost E2E_PG_PASSWORD=... python tests/e2e_http/run_gamification_privacy.py


Verifica: autenticación con tokens opacos vía introspección RFC 7662 (stub HTTP local de KronIAM),
tope diario por emisor (429 + rechazo registrado), ocultarse del leaderboard global y de la liga semanal,
exportación ARCO con sección de gamificación y supresión en cascada con reintento.
"""

import os
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import IO

import httpx
import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kroniam_stub import KronIAMStubServer  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BACK = ROOT / "backend"
WORK = Path(os.getenv("E2E_WORK_DIR", str(Path(tempfile.gettempdir()) / "kronlearn_e2e_http")))
WORK.mkdir(parents=True, exist_ok=True)
# Base PostgreSQL desechable: el script la borra y la recrea. Nunca apuntarlo a una base con datos reales.
PG_HOST = os.getenv("E2E_PG_HOST", "localhost")
PG_PORT = os.getenv("E2E_PG_PORT", "5432")
PG_USER = os.getenv("E2E_PG_USER", "postgres")
PG_PASSWORD = os.getenv("E2E_PG_PASSWORD", "postgres")
DB = os.getenv("E2E_DB", "kronlearn_e2e")
if not DB.endswith("_e2e"):
    raise SystemExit("E2E_DB debe terminar en _e2e: el script borra y recrea esa base")
PG = f"host={PG_HOST} port={PG_PORT} user={PG_USER} password={PG_PASSWORD}"
DB_URL = f"postgresql+psycopg://{PG_USER}:{PG_PASSWORD}@{PG_HOST}:{PG_PORT}/{DB}"
SALT = "e2e-salt"
KEYS = "profile:psecret,levels:lsecret,challenges:csecret,gamification:gsecret"
PORTS = {"gamification": 18002, "learner-profile": 18001, "challenges": 18030,
         "curriculum": 18007, "evaluation": 18006, "certificates": 18008,
         "coaching": 18020, "activities": 18004, "learning-paths": 18003, "notifications": 18005}
results: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    results.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""), flush=True)


def sql(query: str, params=(), fetch=True):
    with psycopg.connect(f"{PG} dbname={DB}", autocommit=True) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall() if fetch else None


def reset_db() -> None:
    with psycopg.connect(f"{PG} dbname=postgres", autocommit=True) as conn:
        conn.execute(f"DROP DATABASE IF EXISTS {DB} WITH (FORCE)")
        conn.execute(f"CREATE DATABASE {DB}")
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT / "db", check=True, capture_output=True,  # noqa: S603
                   env={**os.environ, "DATABASE_URL": DB_URL})


_kroniam: KronIAMStubServer | None = None
_token_cache: dict[tuple[str, tuple[str, ...]], str] = {}


def start_kroniam() -> KronIAMStubServer:
    global _kroniam
    if _kroniam is None:
        _kroniam = KronIAMStubServer(host="127.0.0.1", port=0).start()
    _token_cache.clear()
    return _kroniam


def stop_kroniam() -> None:
    global _kroniam
    _token_cache.clear()
    if _kroniam is not None:
        _kroniam.stop()
        _kroniam = None


def token(user_ref: str, *, roles: list[str] | None = None) -> dict[str, str]:
    if _kroniam is None:
        raise RuntimeError("start_kroniam() debe ejecutarse antes de emitir tokens")
    role_key = tuple(roles) if roles is not None else ("user",)
    cache_key = (user_ref, role_key)
    opaque = _token_cache.get(cache_key)
    if opaque is None:
        opaque = _kroniam.issue_token(user_ref, roles=role_key)
        _token_cache[cache_key] = opaque
    return _kroniam.bearer_headers(opaque)


procs: dict[str, subprocess.Popen] = {}
log_files: dict[str, IO[str]] = {}


def start(svc: str) -> None:
    if _kroniam is None:
        raise RuntimeError("start_kroniam() debe ejecutarse antes de iniciar servicios")
    port = PORTS[svc]
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join([str(BACK / svc), str(BACK / "shared"), str(ROOT / "db")]),
        "APP_ENV": "dev",
        "DATABASE_URL": DB_URL,
        "POSTGRES_USER": PG_USER, "POSTGRES_PASSWORD": PG_PASSWORD, "POSTGRES_DB": DB,
        "POSTGRES_HOST": PG_HOST, "POSTGRES_PORT": PG_PORT,
        **_kroniam.env_vars(),
        "INTERNAL_API_KEYS": KEYS, "PII_PSEUDONYM_SALT": SALT,
        "POINTS_DAILY_CAP_PER_ISSUER": "2000",
        "GAMIFICATION_URL": f"http://127.0.0.1:{PORTS['gamification']}",
        "CURRICULUM_URL": f"http://127.0.0.1:{PORTS['curriculum']}",
        "EVALUATION_URL": f"http://127.0.0.1:{PORTS['evaluation']}",
        "CHALLENGES_URL": f"http://127.0.0.1:{PORTS['challenges']}",
        "CERTIFICATES_URL": f"http://127.0.0.1:{PORTS['certificates']}",
        "COACHING_URL": f"http://127.0.0.1:{PORTS['coaching']}",
        "ACTIVITIES_URL": f"http://127.0.0.1:{PORTS['activities']}",
        "LEARNING_PATHS_URL": f"http://127.0.0.1:{PORTS['learning-paths']}",
        "NOTIFICATIONS_URL": f"http://127.0.0.1:{PORTS['notifications']}",
        "PRIVACY_HTTP_TIMEOUT_SECONDS": "3",
        "LLM_FALLBACK_CHAIN": "deterministic",
    }
    log = open(WORK / f"{svc}.log", "w", encoding="utf-8")
    log_files[svc] = log
    procs[svc] = subprocess.Popen(  # noqa: S603
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=BACK / svc, env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            if httpx.get(f"http://127.0.0.1:{port}/health", timeout=1).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        if procs[svc].poll() is not None:
            break
        time.sleep(0.5)
    raise SystemExit(f"{svc} no arrancó; ver {WORK / f'{svc}.log'}")


def stop(svc: str) -> None:
    proc = procs.pop(svc)
    proc.terminate()
    proc.wait(10)
    log = log_files.pop(svc, None)
    if log is not None:
        log.close()


def main() -> None:
    sys.path[:0] = [str(BACK / "shared")]
    from kronlearn_shared.security.encryption import pseudonymize_ref

    reset_db()
    kroniam = start_kroniam()
    for svc in ("gamification", "learner-profile", "challenges", "curriculum", "evaluation",
                "coaching", "activities", "learning-paths", "notifications"):
        start(svc)  # certificates queda apagado a propósito: la supresión debe quedar parcial
    gam = f"http://127.0.0.1:{PORTS['gamification']}/api/v1/gamification"
    prof = f"http://127.0.0.1:{PORTS['learner-profile']}/api/v1/privacy"
    chal = f"http://127.0.0.1:{PORTS['challenges']}/api/v1/challenges"
    alice, bob, carol = "e2e-alice", "e2e-bob", "e2e-carol"
    levels = {"X-API-KEY": "levels:lsecret"}

    # 0) Autenticación por introspección RFC 7662 (KronIAM)
    r_unknown = httpx.get(f"{gam}/ranking/me", headers=kroniam.bearer_headers("kroniam_e2e_invalid"))
    check("KronIAM RFC 7662 rechaza token opaco desconocido con 401", r_unknown.status_code == 401,
          str(r_unknown.status_code))
    revoked_tok = kroniam.issue_token("e2e-revoked")
    kroniam.revoke_token(revoked_tok)
    r_revoked = httpx.get(f"{gam}/ranking/me", headers=kroniam.bearer_headers(revoked_tok))
    check("KronIAM RFC 7662 rechaza token revocado con 401", r_revoked.status_code == 401,
          str(r_revoked.status_code))
    short_tok = kroniam.issue_token("e2e-short-ttl", ttl_seconds=1.0)
    r_short_ok = httpx.get(f"{gam}/ranking/me", headers=kroniam.bearer_headers(short_tok))
    time.sleep(1.2)
    r_short_exp = httpx.get(f"{gam}/ranking/me", headers=kroniam.bearer_headers(short_tok))
    check("KronIAM RFC 7662 acepta token activo y lo rechaza al expirar exp",
          r_short_ok.status_code == 200 and r_short_exp.status_code == 401,
          f"{r_short_ok.status_code}/{r_short_exp.status_code}")

    # 1) Otorgamientos y tope diario por emisor
    for user, pts in ((alice, 300), (bob, 200), (carol, 100)):
        r = httpx.post(f"{gam}/points/add-internal", headers=levels, json={
            "user_ref": user, "points": pts, "source": "level_passed", "reason": "Nivel aprobado",
            "idempotency_key": f"seed-{user}"})
        check(f"otorga {pts} XP a {user}", r.status_code == 200, str(r.status_code))
    r = httpx.post(f"{gam}/points/add-internal", headers=levels, json={
        "user_ref": alice, "points": 1800, "source": "level_passed", "reason": "Exceso", "idempotency_key": "over"})
    check("tope diario: 300+1800 > 2000 responde 429", r.status_code == 429, str(r.status_code))
    retry_after = int(r.headers.get("Retry-After", "0"))
    check("429 trae Retry-After hasta medianoche UTC", 0 < retry_after <= 86400, f"Retry-After={retry_after}")
    rej = sql("select issuer_service, points, reason from points_award_rejections where user_ref=%s", (alice,))
    check("el intento queda en points_award_rejections", rej == [("levels", 1800, "daily_cap")], str(rej))
    bal = sql("select total_points from user_points where user_ref=%s", (alice,))[0][0]
    check("el saldo no cambió tras el rechazo", bal == 300, str(bal))
    r = httpx.post(f"{gam}/points/add-internal", headers={"X-API-KEY": "challenges:csecret"}, json={
        "user_ref": alice, "points": 100, "source": "duel_result", "reason": "Duelo", "idempotency_key": "duel-1"})
    check("el tope es por emisor: otro servicio sí puede otorgar", r.status_code == 200, str(r.status_code))

    # 2) Ocultarse del leaderboard global y de la liga semanal
    challenge_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    sql("insert into challenges(id,challenger_ref,challenged_ref,topic,status,created_at,updated_at) "
        "values (%s,%s,%s,'sql','completed',%s,%s)", (challenge_id, alice, bob, now, now), fetch=False)
    for user, correct in ((alice, 9), (bob, 5)):
        sql("insert into challenge_duel_scores(id,challenge_id,user_ref,pseudonym_handle,correct_answers,"
            "total_questions,accuracy,submitted_at) values (%s,%s,%s,%s,%s,10,%s,%s)",
            (str(uuid.uuid4()), challenge_id, user, pseudonymize_ref(user, SALT), correct, correct * 10.0, now),
            fetch=False)
    h_alice = pseudonymize_ref(alice, SALT)
    league = httpx.get(f"{chal}/leagues/weekly", headers=token(bob)).json()
    check("antes de ocultarse alice aparece en la liga", h_alice in [e["handle"] for e in league])

    r = httpx.put(f"{gam}/preferences/me", headers=token(alice), json={"show_in_leaderboard": False})
    check("PUT /preferences/me guarda show_in_leaderboard=false",
          r.status_code == 200 and r.json() == {"show_in_leaderboard": False}, r.text)
    ranking = httpx.get(f"{gam}/ranking", headers=token(bob)).json()
    handles = [e["handle"] for e in ranking]
    check("alice no aparece en el ranking global", h_alice not in handles, str(handles))
    check("los demás suben sin huecos (bob es 1.º)", ranking[0]["rank"] == 1 and ranking[0]["is_me"], str(ranking[0]))
    me = httpx.get(f"{gam}/ranking/me", headers=token(alice)).json()
    check("ranking/me de alice informa hidden=true", me.get("hidden") is True, str(me))
    hidden = httpx.get(f"{gam}/internal/leaderboard/hidden-handles", headers={"X-API-KEY": "challenges:csecret"}).json()
    check("hidden-handles exige clave y devuelve el seudónimo", hidden == {"handles": [h_alice]}, str(hidden))
    check("hidden-handles sin clave responde 401/403",
          httpx.get(f"{gam}/internal/leaderboard/hidden-handles").status_code in (401, 403))
    league = httpx.get(f"{chal}/leagues/weekly", headers=token(bob)).json()
    check("liga: dentro de los 60 s de caché la lista anterior sigue vigente (diseño documentado)",
          h_alice in [e["handle"] for e in league])
    time.sleep(61)
    league = httpx.get(f"{chal}/leagues/weekly", headers=token(bob)).json()
    check("al vencer la caché alice deja de aparecer en la liga semanal", h_alice not in [e["handle"] for e in league], str(league))

    # 3) Exportación ARCO
    r = httpx.get(f"{prof}/export", headers=token(alice), timeout=20)
    body = r.json()
    g = body.get("services", {}).get("gamification", {})
    check("export: 200 con sección gamification", r.status_code == 200 and g.get("total_points") == 400,
          f"status={r.status_code} total={g.get('total_points')}")
    check("export incluye preferencias, ledger y rechazos",
          g.get("preferences") == {"show_in_leaderboard": False} and len(g.get("transactions", [])) == 2
          and len(g.get("award_rejections", [])) == 1)
    check("export no expone actor_ref", all("actor_ref" not in t for t in g.get("transactions", [])))
    check("export reúne los 7 servicios con exportación sin faltantes",
          set(body.get("services", {})) == {"gamification", "curriculum", "evaluation", "coaching", "activities",
                                            "learning-paths", "notifications"}
          and body.get("unavailable_services") == [], f"{list(body.get('services', {}))} {body.get('unavailable_services')}")

    # 4) Supresión en cascada con un servicio caído y reintento
    r = httpx.delete(f"{prof}/me", headers=token(alice), timeout=20)
    body = r.json()
    check("DELETE /privacy/me con certificates caído → partial", r.status_code == 200 and body["status"] == "partial",
          str(body.get("services")))
    check("los otros 8 servicios quedan erased",
          [s for s, v in body["services"].items() if v == "erased"].__len__() == 8)
    left = {t: sql(f"select count(*) from {t} where user_ref=%s", (alice,))[0][0] for t in (  # noqa: S608
        "user_points", "points_transactions", "user_badges", "user_streaks", "user_study_days",
        "points_award_rejections", "challenge_duel_scores")}
    check("no quedan filas de alice en gamificación ni en duelos", not any(left.values()), str(left))
    ranking = httpx.get(f"{gam}/ranking", headers=token(bob)).json()
    check("el ranking sigue consistente tras la supresión", [e["total_points"] for e in ranking] == [200, 100])

    start("certificates")
    r = httpx.post(f"{prof}/internal/erasure/retry", headers={"X-API-KEY": "profile:psecret"}, timeout=20)
    check("retry sin clave válida es rechazado",
          httpx.post(f"{prof}/internal/erasure/retry", headers={"X-API-KEY": "x"}).status_code in (401, 403))
    check("retry completa certificates", r.status_code == 200, r.text[:300])
    dsar = sql("select request_type, status from dsar_requests order by requested_at")
    check("el DSAR de supresión queda completed", ("delete", "completed") in dsar, str(dsar))
    ev = sql("select status from outbox_events where event_type='privacy.user_erasure_requested'")
    check("el evento outbox queda procesado", ev and all(s[0] == "processed" for s in ev), str(ev))

    # 5) Exportación con un servicio caído: se informa y el DSAR queda parcial
    stop("evaluation")
    r = httpx.get(f"{prof}/export", headers=token(bob), timeout=20)
    check("export con evaluation caído lo lista en unavailable_services",
          r.status_code == 200 and r.json().get("unavailable_services") == ["evaluation"], str(r.json().get("unavailable_services")))
    dsar = sql("select status from dsar_requests where user_ref=%s and request_type='export'", (bob,))
    check("ese DSAR de exportación queda partial", dsar == [("partial",)], str(dsar))
    check("KronIAM atendió solicitudes reales de introspección RFC 7662",
          kroniam.discovery_count >= 1 and kroniam.introspection_count >= 1,
          f"discovery={kroniam.discovery_count} introspect={kroniam.introspection_count}")

    for svc in list(procs):
        stop(svc)
    stop_kroniam()
    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} verificaciones OK")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    try:
        main()
    finally:
        for p in procs.values():
            p.terminate()
        for f in log_files.values():
            f.close()
        stop_kroniam()
