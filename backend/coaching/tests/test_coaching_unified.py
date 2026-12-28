"""Tests unitarios, de integración y E2E para KRONLEARN-COACHING-SERVICE."""

import pytest
from fastapi.testclient import TestClient
from kronlearn_shared.security import KronIAMMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture(autouse=True)
def consents(monkeypatch):
    """learner-profile simulado: por defecto el usuario consintió todo; cada prueba puede cambiarlo."""
    from kronlearn_shared.privacy import ConsentChecker

    granted = {"purposes": frozenset({"educational_profiling", "ai_external_processing", "affective_coaching"})}

    async def _granted(self, user_ref):
        return granted["purposes"]

    monkeypatch.setattr(ConsentChecker, "granted", _granted)
    return granted


def _build_test_app(tmp_path, monkeypatch):
    kroniam = KronIAMMock().install(monkeypatch)
    token = kroniam.issue_token("user-33", username="Marie Curie")

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("LLM_PROVIDER", "deterministic")
    monkeypatch.setenv("LLM_FALLBACK_CHAIN", "deterministic")
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "http://localhost:4200")
    monkeypatch.setenv("INTERNAL_API_KEYS", "profile:coaching-secret")

    from app.core.config import get_settings

    get_settings.cache_clear()

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    import app.db.session as session_mod
    import app.models.coaching  # noqa: F401

    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    return app, token


def test_coaching_persistence_bias_guard_coach_and_fatigue(tmp_path, monkeypatch):
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}", "X-Trace-ID": "trace-coaching-1"}

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # 1. Init + Continue conversacional con persistencia real (commit)
        r_init = client.post(
            "/api/v1/chat/init",
            headers=headers,
            json={"topic": "Química Orgánica"},
        )
        assert r_init.status_code == 200
        assert "Química Orgánica" in r_init.json()["reply"]
        assert "Marie Curie" in r_init.json()["reply"]

        r_cont = client.post(
            "/api/v1/chat/continue",
            headers=headers,
            json={"message": "Me siento estresado con las reacciones"},
        )
        assert r_cont.status_code == 200
        assert r_cont.json()["emotion"] == "estresado"

        # Verificar que un segundo init recuerda el estado persistido (bug fix V2 commit)
        r_init2 = client.post(
            "/api/v1/chat/init",
            headers=headers,
            json={"topic": "Química Orgánica"},
        )
        assert r_init2.status_code == 200
        assert "estresado" in r_init2.json()["reply"]

        # 2. Feedback con bias_guard case-insensitive + GET
        r_fb = client.post(
            "/api/v1/coaching/feedback",
            headers=headers,
            json={"module_id": "mod-chem-1", "topic": "Química Orgánica", "summary": "NO SIRVES PARA esto"},
        )
        assert r_fb.status_code == 200
        assert r_fb.json()["bias_adjusted"] is True
        assert "no sirves para" not in r_fb.json()["feedback"].lower()

        r_fb_get = client.get("/api/v1/coaching/feedback/mod-chem-1", headers=headers)
        assert r_fb_get.status_code == 200

        # 3. Coach y Fatiga (respeta idioma y umbral real)
        r_coach = client.post(
            "/api/v1/coaching/coach",
            headers=headers,
            json={"topic": "Química Orgánica", "goal": "Dominar enlaces"},
        )
        assert r_coach.status_code == 200
        assert "Química Orgánica" in r_coach.json()["message"]

        r_fat_ok = client.post(
            "/api/v1/coaching/fatigue-events",
            headers=headers,
            json={"minutes_active": 15, "error_streak": 0, "language": "es"},
        )
        assert r_fat_ok.json()["suggest_break"] is False

        r_fat_break = client.post(
            "/api/v1/coaching/fatigue-events",
            headers=headers,
            json={"minutes_active": 50, "error_streak": 0, "language": "en"},
        )
        assert r_fat_break.json()["suggest_break"] is True
        assert "5-minute break" in r_fat_break.json()["message"]


def test_internal_privacy_export_and_erasure(tmp_path, monkeypatch):
    """ARCO: profile exporta y suprime la conversación y el estado emocional (dato sensible) del usuario."""
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}
    internal = {"X-API-KEY": "profile:coaching-secret"}
    base = "/api/v1/coaching/internal/privacy"

    with TestClient(app) as client:
        client.post("/api/v1/chat/init", headers=headers, json={"topic": "Química"})
        client.post("/api/v1/chat/continue", headers=headers, json={"message": "Me siento estresado"})
        client.post(
            "/api/v1/coaching/feedback",
            headers=headers,
            json={"module_id": "m-1", "topic": "Química", "summary": "Bien"},
        )

        # El JWT del propio estudiante no sirve: solo servicios con X-API-KEY.
        assert client.get(f"{base}/export/user-33", headers=headers).status_code == 401
        assert client.get(f"{base}/export/user-33", headers={"X-API-KEY": "otra"}).status_code == 403

        exported = client.get(f"{base}/export/user-33", headers=internal).json()
        assert exported["service"] == "coaching"
        assert exported["context"]["emotional_state"] == "estresado"
        assert any("estresado" in t["content"] for t in exported["conversation"])
        assert exported["interactions"][0]["context_type"] == "feedback"

        erased = client.delete(f"{base}/erasure/user-33", headers=internal).json()
        assert erased["deleted"]["coaching_user_context"] == 1
        assert erased["deleted"]["coaching_conversation_turns"] >= 2
        assert erased["deleted"]["coaching_interactions"] >= 1

        after = client.get(f"{base}/export/user-33", headers=internal).json()
        assert after["context"] is None and after["conversation"] == [] and after["interactions"] == []
        again = client.delete(f"{base}/erasure/user-33", headers=internal).json()
        assert set(again["deleted"].values()) == {0}


def test_without_affective_consent_emotion_is_not_detected_nor_stored(tmp_path, monkeypatch, consents):
    """Sin consentimiento afectivo el coach responde, pero no registra el estado emocional."""
    consents["purposes"] = frozenset({"educational_profiling"})
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}"}

    from app.services.coaching_service import CoachingService

    modes: list[bool] = []
    original = CoachingService._gateway

    def _spy(external_allowed=True):
        modes.append(external_allowed)
        return original(external_allowed)

    monkeypatch.setattr(CoachingService, "_gateway", staticmethod(_spy))

    with TestClient(app) as client:
        client.post("/api/v1/chat/init", headers=headers, json={"topic": "Química"})
        r = client.post("/api/v1/chat/continue", headers=headers, json={"message": "Me siento estresado"})
        assert r.status_code == 200 and r.json()["emotion"] == "neutral"
        exported = client.get(
            "/api/v1/coaching/internal/privacy/export/user-33", headers={"X-API-KEY": "profile:coaching-secret"}
        ).json()
    assert exported["context"]["emotional_state"] == "neutral"
    assert all(t["emotion"] in (None, "neutral") for t in exported["conversation"])
    assert modes == [False]  # sin consentimiento de IA externa: solo modelos locales

