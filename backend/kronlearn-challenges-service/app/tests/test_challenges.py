"""Tests unitarios y de integración para KRONLEARN-CHALLENGES-SERVICE."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from kronlearn_shared.contracts import GAMIFICATION_ENDPOINTS, NotificationSendContract, PointsAwardContract
from kronlearn_shared.contracts.testing import assert_matches_contract
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _make_rsa_and_tokens():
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
    t1 = jwt.encode({"sub": "u1", "exp": datetime.now(timezone.utc) + timedelta(minutes=10)}, priv_pem, algorithm="RS256")
    t2 = jwt.encode({"sub": "u2", "exp": datetime.now(timezone.utc) + timedelta(minutes=10)}, priv_pem, algorithm="RS256")
    t3 = jwt.encode({"sub": "u3", "exp": datetime.now(timezone.utc) + timedelta(minutes=10)}, priv_pem, algorithm="RS256")
    return pub_pem, t1, t2, t3


def _setup_test_app(tmp_path, monkeypatch):
    pub_pem, t1, t2, t3 = _make_rsa_and_tokens()
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PATH", str(pem_file))
    monkeypatch.setenv("IA_CHALLENGES_TOKEN", "ch-secret")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "http://localhost:4200")
    monkeypatch.setenv("INTERNAL_API_KEYS", "")

    from app.core.config import get_settings
    from app.core.rate_limiter import reset_rate_limiters

    get_settings.cache_clear()
    reset_rate_limiters()

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    import app.db.session as session_mod
    import app.models.challenge  # noqa: F401

    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    return app, TestingSessionLocal, t1, t2, t3


def test_challenges_auth_send_and_status_lifecycle(tmp_path, monkeypatch):
    app, TestingSessionLocal, t1, t2, t3 = _setup_test_app(tmp_path, monkeypatch)

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # Auto-reto rechazado con 400
        r_self = client.post(
            "/api/v1/challenges/send",
            headers={"Authorization": f"Bearer {t1}"},
            json={"challenged_ref": "u1", "topic": "Finanzas Personales"},
        )
        assert r_self.status_code == 400

        # Enviar reto con notificación X-API-KEY
        mock_notif = MagicMock(status_code=201)
        mock_notif.json.return_value = {"ok": True}
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_notif)) as mock_post:
            r_send = client.post(
                "/api/v1/challenges/send",
                headers={"Authorization": f"Bearer {t1}"},
                json={"challenged_ref": "u2", "topic": "Finanzas Personales", "message": "¿Aceptas el reto?"},
            )
            assert r_send.status_code == 201
            ch_id = r_send.json()["id"]
            assert mock_post.call_args.kwargs["headers"]["X-API-KEY"] == "ch-secret"
            sent = mock_post.call_args.kwargs["json"]
            assert sent["type"] == "challenge_received"
            # Contrato compartido: texto visible y handle del retador, nunca su user_ref
            assert_matches_contract(NotificationSendContract, sent)
            assert "u1" not in sent["payload"].values()
            assert sent["payload"]["challenger_handle"].startswith("anon:")
            # El texto del retador vive solo en challenges (que lo redacta si se suprime su cuenta)
            assert "¿Aceptas el reto?" not in sent["payload"].values()
            assert sent["idempotency_key"] == f"challenge:{ch_id}:received"
            assert "Finanzas Personales" in sent["payload"]["message"]

            # Duplicado pendiente mismo par + tema -> 409
            r_dup = client.post(
                "/api/v1/challenges/send",
                headers={"Authorization": f"Bearer {t1}"},
                json={"challenged_ref": "u2", "topic": "Finanzas Personales"},
            )
            assert r_dup.status_code == 409

        # PATCH /{id}/status requiere JWT y prohíbe terceros
        assert client.patch(f"/api/v1/challenges/{ch_id}/status", json={"status": "accepted"}).status_code == 401
        assert (
            client.patch(
                f"/api/v1/challenges/{ch_id}/status",
                headers={"Authorization": f"Bearer {t3}"},
                json={"status": "accepted"},
            ).status_code
            == 403
        )
        # Retador no puede aceptar su propio reto
        assert (
            client.patch(
                f"/api/v1/challenges/{ch_id}/status",
                headers={"Authorization": f"Bearer {t1}"},
                json={"status": "accepted"},
            ).status_code
            == 403
        )

        # Aceptar emite notificación challenge_status al retador
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_notif)) as mock_status_post:
            r_acc = client.patch(
                f"/api/v1/challenges/{ch_id}/status",
                headers={"Authorization": f"Bearer {t2}"},
                json={"status": "accepted"},
            )
            assert r_acc.status_code == 200
            assert r_acc.json()["status"] == "accepted"
            status_sent = mock_status_post.call_args.kwargs["json"]
            assert status_sent["type"] == "challenge_status"
            assert status_sent["user_ref"] == "u1"
            assert_matches_contract(NotificationSendContract, status_sent)
            assert "u2" not in status_sent["payload"].values()
            assert status_sent["payload"]["message"] == "Aceptaron tu reto sobre «Finanzas Personales»."
            assert status_sent["idempotency_key"] == f"challenge:{ch_id}:accepted"

        # Listar /me con filtros role y status
        assert len(client.get("/api/v1/challenges/me?role=received&status=accepted", headers={"Authorization": f"Bearer {t2}"}).json()) == 1
        assert len(client.get("/api/v1/challenges/me?role=sent&status=accepted", headers={"Authorization": f"Bearer {t2}"}).json()) == 0

        # Duelo 1v1 persistido en DB y protección contra sobrescritura (409)
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_notif)) as mock_duel_post:
            s1 = client.post(
                f"/api/v1/challenges/{ch_id}/submit-score",
                headers={"Authorization": f"Bearer {t1}"},
                json={"correct_answers": 4, "total_questions": 5},
            )
            assert s1.status_code == 200
            assert s1.json()["is_tie"] is False

            # Doble envío del mismo participante -> 409
            s1_dup = client.post(
                f"/api/v1/challenges/{ch_id}/submit-score",
                headers={"Authorization": f"Bearer {t1}"},
                json={"correct_answers": 5, "total_questions": 5},
            )
            assert s1_dup.status_code == 409

            s2 = client.post(
                f"/api/v1/challenges/{ch_id}/submit-score",
                headers={"Authorization": f"Bearer {t2}"},
                json={"correct_answers": 5, "total_questions": 5},
            )
            assert s2.status_code == 200
            assert s2.json()["status"] == "completed"
            assert s2.json()["winner_handle"].startswith("anon:")
            assert s2.json()["is_tie"] is False
            # u2 (100 %) gana; el aviso de cierre llega a u1 con el resultado y sin user_ref ajenos
            duel_notices = [
                c.kwargs["json"] for c in mock_duel_post.call_args_list if c.args[0].endswith("/notifications/send")
            ]
            assert len(duel_notices) == 1
            assert_matches_contract(NotificationSendContract, duel_notices[0])
            assert duel_notices[0]["user_ref"] == "u1"
            assert duel_notices[0]["payload"]["message"] == (
                "El duelo sobre «Finanzas Personales» terminó: esta vez ganó tu rival."
            )
            assert "u2" not in duel_notices[0]["payload"].values()

            # Envío tras completed -> 409
            s2_after = client.post(
                f"/api/v1/challenges/{ch_id}/submit-score",
                headers={"Authorization": f"Bearer {t2}"},
                json={"correct_answers": 5, "total_questions": 5},
            )
            assert s2_after.status_code == 409

        # Verificar persistencia real en tabla challenge_duel_scores
        from app.models.challenge import ChallengeDuelScore

        with TestingSessionLocal() as db:
            assert db.query(ChallengeDuelScore).filter_by(challenge_id=ch_id).count() == 2

        league = client.get("/api/v1/challenges/leagues/weekly", headers={"Authorization": f"Bearer {t1}"})
        assert league.status_code == 200
        assert len(league.json()) == 2
        assert league.json()[0]["handle"].startswith("anon:")
        assert league.json()[0]["wins"] == 1


def test_cycle1_tie_cancellation_and_weekly_window(tmp_path, monkeypatch):
    app, TestingSessionLocal, t1, t2, _t3 = _setup_test_app(tmp_path, monkeypatch)
    mock_notif = MagicMock(status_code=201)
    mock_notif.json.return_value = {"ok": True}

    with TestClient(app) as client, patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_notif)):
        # Retador puede cancelar reto enviado, retado no puede cancelar
        r_cancel_ch = client.post(
            "/api/v1/challenges/send",
            headers={"Authorization": f"Bearer {t1}"},
            json={"challenged_ref": "u2", "topic": "SQL Avanzado"},
        )
        assert r_cancel_ch.status_code == 201
        cancel_id = r_cancel_ch.json()["id"]

        assert (
            client.patch(
                f"/api/v1/challenges/{cancel_id}/status",
                headers={"Authorization": f"Bearer {t2}"},
                json={"status": "cancelled"},
            ).status_code
            == 403
        )
        r_cancelled = client.patch(
            f"/api/v1/challenges/{cancel_id}/status",
            headers={"Authorization": f"Bearer {t1}"},
            json={"status": "cancelled"},
        )
        assert r_cancelled.status_code == 200
        assert r_cancelled.json()["status"] == "cancelled"

        # Duelo con empate -> winner_handle=None, is_tie=True, 0 wins en liga
        r_tie_ch = client.post(
            "/api/v1/challenges/send",
            headers={"Authorization": f"Bearer {t1}"},
            json={"challenged_ref": "u2", "topic": "Algoritmos"},
        )
        tie_id = r_tie_ch.json()["id"]
        assert (
            client.patch(
                f"/api/v1/challenges/{tie_id}/status",
                headers={"Authorization": f"Bearer {t2}"},
                json={"status": "accepted"},
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/api/v1/challenges/{tie_id}/submit-score",
                headers={"Authorization": f"Bearer {t1}"},
                json={"correct_answers": 4, "total_questions": 5},
            ).status_code
            == 200
        )
        res_tie = client.post(
            f"/api/v1/challenges/{tie_id}/submit-score",
            headers={"Authorization": f"Bearer {t2}"},
            json={"correct_answers": 4, "total_questions": 5},
        )
        assert res_tie.status_code == 200
        assert res_tie.json()["is_tie"] is True
        assert res_tie.json()["winner_handle"] is None

        league_now = client.get("/api/v1/challenges/leagues/weekly", headers={"Authorization": f"Bearer {t1}"}).json()
        assert len(league_now) == 2
        assert all(entry["wins"] == 0 for entry in league_now)
        # Empate exacto: ambos comparten la posición 1 y solo la fila de quien consulta lleva is_me.
        assert [entry["rank"] for entry in league_now] == [1, 1]
        assert sum(entry["is_me"] for entry in league_now) == 1
        assert league_now == sorted(league_now, key=lambda e: e["handle"])

        # Quien pidió no aparecer (preferencia en gamificación) se excluye y no deja hueco.
        hidden = frozenset({league_now[0]["handle"]})
        with patch(
            "app.services.challenge_service.ChallengeService.hidden_league_handles",
            new=AsyncMock(return_value=hidden),
        ):
            league_hidden = client.get(
                "/api/v1/challenges/leagues/weekly", headers={"Authorization": f"Bearer {t1}"}
            ).json()
        assert [e["handle"] for e in league_hidden] == [league_now[1]["handle"]]
        assert league_hidden[0]["rank"] == 1

        # Ventana semanal: scores de hace 10 días quedan excluidos
        from app.models.challenge import ChallengeDuelScore

        with TestingSessionLocal() as db:
            old_ts = datetime.now(timezone.utc) - timedelta(days=10)
            db.query(ChallengeDuelScore).update({ChallengeDuelScore.submitted_at: old_ts})
            db.commit()

        league_empty = client.get("/api/v1/challenges/leagues/weekly", headers={"Authorization": f"Bearer {t1}"}).json()
        assert league_empty == []


def test_cycle2_rate_limit_gdpr_erasure_gamification_and_prod_openapi(tmp_path, monkeypatch):
    monkeypatch.setenv("CHALLENGE_SEND_RATE_LIMIT", "2")
    monkeypatch.setenv("CHALLENGE_SEND_RATE_WINDOW_SECONDS", "60")
    monkeypatch.setenv("INTERNAL_API_KEYS", "internal-secret-key")
    app, TestingSessionLocal, t1, t2, _t3 = _setup_test_app(tmp_path, monkeypatch)
    monkeypatch.setenv("INTERNAL_API_KEYS", "internal-secret-key")
    from app.core.config import get_settings

    get_settings.cache_clear()

    post_calls: list[tuple[str, dict]] = []

    async def _fake_post(self, url, **kwargs):
        post_calls.append((str(url), kwargs))
        # Simular fallo parcial en gamification para comprobar resiliencia best-effort
        resp = MagicMock()
        if "gamification" in str(url):
            resp.status_code = 200
            resp.json.return_value = {"ok": True}
        else:
            resp.status_code = 201
            resp.json.return_value = {"ok": True}
        return resp

    with TestClient(app) as client, patch("httpx.AsyncClient.post", new=_fake_post):
        # 1. Rate limiting proxy-aware con Retry-After
        r1 = client.post(
            "/api/v1/challenges/send",
            headers={"Authorization": f"Bearer {t1}", "X-Forwarded-For": "203.0.113.10"},
            json={"challenged_ref": "u2", "topic": "Tema Uno", "message": "Hola u2"},
        )
        assert r1.status_code == 201
        ch_id = r1.json()["id"]

        r2 = client.post(
            "/api/v1/challenges/send",
            headers={"Authorization": f"Bearer {t1}", "X-Forwarded-For": "203.0.113.10"},
            json={"challenged_ref": "u2", "topic": "Tema Dos"},
        )
        assert r2.status_code == 201

        r3 = client.post(
            "/api/v1/challenges/send",
            headers={"Authorization": f"Bearer {t1}", "X-Forwarded-For": "203.0.113.10"},
            json={"challenged_ref": "u2", "topic": "Tema Tres"},
        )
        assert r3.status_code == 429
        assert int(r3.headers["Retry-After"]) >= 1

        # 2. Completar duelo -> dispara XP en gamification/points/add-internal
        assert (
            client.patch(
                f"/api/v1/challenges/{ch_id}/status",
                headers={"Authorization": f"Bearer {t2}"},
                json={"status": "accepted"},
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/api/v1/challenges/{ch_id}/submit-score",
                headers={"Authorization": f"Bearer {t1}"},
                json={"correct_answers": 5, "total_questions": 5},
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/api/v1/challenges/{ch_id}/submit-score",
                headers={"Authorization": f"Bearer {t2}"},
                json={"correct_answers": 3, "total_questions": 5},
            ).status_code
            == 200
        )

        award_path = GAMIFICATION_ENDPOINTS["award"][1]
        gamif_calls = [kwargs["json"] for url, kwargs in post_calls if url.endswith(award_path)]
        assert len(gamif_calls) == 2
        for item in gamif_calls:  # contrato: lo que challenges envía es exactamente lo que gamification acepta
            assert_matches_contract(PointsAwardContract, item)
        points_by_user = {item["user_ref"]: item["points"] for item in gamif_calls}
        assert points_by_user == {"u1": 50, "u2": 25}
        assert all(item["idempotency_key"].startswith(f"challenge-duel:{ch_id}:") for item in gamif_calls)
        assert all(item["source"] == "duel_result" and item["source_ref"] == ch_id for item in gamif_calls)
        assert all(item["schema_version"] == "1.0.0" for item in gamif_calls)

        # 3. GDPR Art. 17 endpoint protegido con X-API-KEY
        assert client.post("/api/v1/challenges/internal/erasure/u1").status_code == 401
        assert (
            client.post(
                "/api/v1/challenges/internal/erasure/u1",
                headers={"X-API-KEY": "wrong-key"},
            ).status_code
            == 403
        )
        r_erase = client.post(
            "/api/v1/challenges/internal/erasure/u1",
            headers={"X-API-KEY": "internal-secret-key"},
        )
        assert r_erase.status_code == 200
        body = r_erase.json()
        assert body["user_ref_redacted"] is True
        assert body["challenges_updated"] == 2
        assert body["duel_scores_updated"] == 1

        from app.models.challenge import Challenge, ChallengeDuelScore

        with TestingSessionLocal() as db:
            assert db.query(Challenge).filter(Challenge.challenger_ref == "u1").count() == 0
            assert db.query(ChallengeDuelScore).filter(ChallengeDuelScore.user_ref == "u1").count() == 0
            ch_row = db.query(Challenge).filter(Challenge.id == ch_id).one()
            assert ch_row.challenger_ref.startswith("anon:")
            assert ch_row.message is None

    # 4. OpenAPI deshabilitado en ENV=prod
    monkeypatch.setenv("ENV", "prod")
    get_settings.cache_clear()
    from app.main import create_app

    prod_app = create_app()
    with TestClient(prod_app) as prod_client:
        assert prod_client.get("/docs").status_code == 404
        assert prod_client.get("/redoc").status_code == 404
        assert prod_client.get("/openapi.json").status_code == 404


def test_cycle4_available_degradation_error_paths_and_ready_503(tmp_path, monkeypatch):
    app, _TestingSessionLocal, t1, t2, t3 = _setup_test_app(tmp_path, monkeypatch)

    async def _fake_get_ok(self, url, **kwargs):
        resp = MagicMock(status_code=200)
        if "profile" in str(url):
            resp.json.return_value = {"target_topic": "Ciberseguridad"}
        else:
            # Árbol de learning-paths (CourseTreeContract): challenges solo debe quedarse con la referencia
            resp.json.return_value = [
                {
                    "course_id": "course-1",
                    "title": "Seguridad Web",
                    "topic": "Ciberseguridad",
                    "source": "blueprint",
                    "certifiable": True,
                    "completed": False,
                    "levels": [{"id": "l1", "order_index": 1, "title": "XSS", "passing_threshold": 70.0, "state": "available"}],
                }
            ]
        return resp

    async def _fake_get_fail(self, url, **kwargs):
        resp = MagicMock(status_code=503)
        resp.json.return_value = {}
        return resp

    mock_notif = MagicMock(status_code=201)
    mock_notif.json.return_value = {"ok": True}

    with TestClient(app) as client:
        # GET /available happy path
        with patch("httpx.AsyncClient.get", new=_fake_get_ok):
            r_avail = client.get("/api/v1/challenges/available", headers={"Authorization": f"Bearer {t1}"})
            assert r_avail.status_code == 200
            assert r_avail.json() == {
                "topic": "Ciberseguridad",
                "courses": [{"course_id": "course-1", "title": "Seguridad Web", "topic": "Ciberseguridad"}],
            }

        # GET /available degradación controlada cuando upstream devuelve 503
        with patch("httpx.AsyncClient.get", new=_fake_get_fail):
            r_deg = client.get("/api/v1/challenges/available", headers={"Authorization": f"Bearer {t1}"})
            assert r_deg.status_code == 200
            assert r_deg.json() == {"topic": "Aprendizaje General", "courses": []}

        # 404 en challenge inexistente
        assert (
            client.patch(
                "/api/v1/challenges/nonexistent-id/status",
                headers={"Authorization": f"Bearer {t1}"},
                json={"status": "accepted"},
            ).status_code
            == 404
        )
        assert (
            client.post(
                "/api/v1/challenges/nonexistent-id/submit-score",
                headers={"Authorization": f"Bearer {t1}"},
                json={"correct_answers": 3, "total_questions": 5},
            ).status_code
            == 404
        )

        # Flujo rejected + transición inválida (400) + submit-score sobre sent/rejected (400) y tercero (403)
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_notif)):
            ch1 = client.post(
                "/api/v1/challenges/send",
                headers={"Authorization": f"Bearer {t1}"},
                json={"challenged_ref": "u2", "topic": "Redes"},
            ).json()["id"]
            client.post(
                "/api/v1/challenges/send",
                headers={"Authorization": f"Bearer {t1}"},
                json={"challenged_ref": "u2", "topic": "Sistemas Operativos"},
            )

            # Paginación limit/offset en /me
            page = client.get(
                "/api/v1/challenges/me?limit=1&offset=1",
                headers={"Authorization": f"Bearer {t1}"},
            )
            assert page.status_code == 200
            assert len(page.json()) == 1

            # Tercero no puede enviar puntaje (403); participante no puede enviar puntaje si está en 'sent' (400)
            assert (
                client.post(
                    f"/api/v1/challenges/{ch1}/submit-score",
                    headers={"Authorization": f"Bearer {t3}"},
                    json={"correct_answers": 2, "total_questions": 5},
                ).status_code
                == 403
            )
            assert (
                client.post(
                    f"/api/v1/challenges/{ch1}/submit-score",
                    headers={"Authorization": f"Bearer {t1}"},
                    json={"correct_answers": 2, "total_questions": 5},
                ).status_code
                == 400
            )

            # Transición inválida sent -> completed (400)
            assert (
                client.patch(
                    f"/api/v1/challenges/{ch1}/status",
                    headers={"Authorization": f"Bearer {t2}"},
                    json={"status": "completed"},
                ).status_code
                == 400
            )

            # Rechazar reto y verificar que ya no admite transición a accepted (400)
            r_rej = client.patch(
                f"/api/v1/challenges/{ch1}/status",
                headers={"Authorization": f"Bearer {t2}"},
                json={"status": "rejected"},
            )
            assert r_rej.status_code == 200
            assert r_rej.json()["status"] == "rejected"
            assert (
                client.patch(
                    f"/api/v1/challenges/{ch1}/status",
                    headers={"Authorization": f"Bearer {t2}"},
                    json={"status": "accepted"},
                ).status_code
                == 400
            )

        # /ready devuelve 503 cuando la DB falla
        with patch("app.db.session.engine.connect", side_effect=RuntimeError("db down")):
            assert client.get("/ready").status_code == 503


def test_hidden_handles_are_cached_and_fall_back_to_last_known_list(monkeypatch):
    import asyncio

    from kronlearn_shared.http import ServiceResult

    from app.services.challenge_service import ChallengeService

    responses = [
        ServiceResult(ok=True, data={"handles": ["anon:oculto"]}, status_code=200),
        ServiceResult(ok=False, data={}, status_code=503, degraded=True, error="HTTP 503"),
    ]
    calls = []

    async def fake_get_json(url, **kwargs):
        calls.append(url)
        return responses[min(len(calls), len(responses)) - 1]

    monkeypatch.setattr(ChallengeService._http_client, "get_json", fake_get_json)
    monkeypatch.setattr(ChallengeService, "_hidden_handles_cache", None)

    assert asyncio.run(ChallengeService.hidden_league_handles()) == {"anon:oculto"}
    assert asyncio.run(ChallengeService.hidden_league_handles()) == {"anon:oculto"}
    assert len(calls) == 1  # segunda lectura desde la caché
    assert calls[0].endswith("/api/v1/gamification/internal/leaderboard/hidden-handles")

    # Caché vencida y gamificación caída: se usa la última lista conocida.
    expired = (0.0, ChallengeService._hidden_handles_cache[1])
    monkeypatch.setattr(ChallengeService, "_hidden_handles_cache", expired)
    assert asyncio.run(ChallengeService.hidden_league_handles()) == {"anon:oculto"}
    assert len(calls) == 2
