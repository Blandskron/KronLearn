"""Tests unitarios, de integración y E2E para KRONLEARN-PROFILE-SERVICE."""

from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _make_rsa_and_token(user_ref: str = "user-101") -> tuple[str, str]:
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
        {"sub": user_ref, "exp": datetime.now(timezone.utc) + timedelta(minutes=10)},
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
    monkeypatch.setenv("INTERNAL_API_KEYS", "ia-agent-secret")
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
    import app.models.profile  # noqa: F401

    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    return app, token


def test_profile_universal_diagnosis_outbox_and_ia_update(tmp_path, monkeypatch):
    app, token = _build_test_app(tmp_path, monkeypatch)
    headers = {"Authorization": f"Bearer {token}", "X-Trace-ID": "trace-prof-1"}

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        # 1. Init universal sobre cualquier tema (ej. Rust / Sistemas Embebidos)
        r_init = client.post(
            "/api/v1/profile/init",
            headers=headers,
            json={
                "full_name": "Linus",
                "country": "FI",
                "age": 30,
                "target_topic": "Programación en Rust",
                "learning_goals": ["Dominar ownership y lifetimes"],
                "prior_knowledge_level": "intermediate",
                "pace": "intensive",
            },
        )
        assert r_init.status_code == 201
        scenarios = r_init.json()["scenarios"]
        assert len(scenarios) == 3
        assert "Rust" in scenarios[0]["title"]

        # 2. Responder escenarios diagnósticos -> genera LearnerProfile + Outbox
        answers = [{"scenario_id": sc["id"], "selected_option": "B"} for sc in scenarios]
        r_ans = client.post("/api/v1/profile/answers", headers=headers, json={"answers": answers})
        assert r_ans.status_code == 200
        fb = r_ans.json()
        assert fb["learner_profile"]["cognitive_profile"]["learning_style"] == "kinesthetic"
        assert fb["outbox_event_id"]

        # 3. Verificar Outbox (solo con X-API-KEY)
        assert client.get("/api/v1/profile/outbox/pending").status_code == 401
        r_out = client.get("/api/v1/profile/outbox/pending", headers={"X-API-KEY": "ia-agent-secret"})
        assert r_out.status_code == 200
        assert r_out.json()[0]["event_type"] == "profile.learner_profile_ready"

        # 4. PATCH /update-from-ia rechazado para usuario normal, permitido para IA con X-API-KEY
        r_forb = client.patch(
            "/api/v1/profile/update-from-ia",
            headers=headers,
            json={"user_ref": "user-101", "pace": "relaxed"},
        )
        assert r_forb.status_code == 401

        r_ia = client.patch(
            "/api/v1/profile/update-from-ia",
            headers={"X-API-KEY": "ia-agent-secret"},
            json={"user_ref": "user-101", "pace": "relaxed", "emotional_state": "motivado"},
        )
        assert r_ia.status_code == 200
        assert r_ia.json()["pace"] == "relaxed"
        assert r_ia.json()["emotional_baseline"]["state"] == "motivado"

        # 5. Aviso de privacidad y ciclo de consentimiento (ISO 29184 / TS 27560)
        notice = client.get("/api/v1/privacy/notice")
        assert notice.status_code == 200
        assert notice.json()["policy_version"] == "2026.12.1"

        grant = client.post(
            "/api/v1/privacy/consents",
            headers=headers,
            json={"purpose": "affective_coaching", "policy_version": "2026.12.1"},
        )
        assert grant.status_code == 201
        assert grant.json()["status"] == "granted"
        assert grant.json()["evidence_hash"]

        listed = client.get("/api/v1/privacy/consents", headers=headers)
        assert listed.status_code == 200
        assert len(listed.json()) == 1

        revoked = client.post(
            "/api/v1/privacy/consents/revoke",
            headers=headers,
            json={"purpose": "affective_coaching"},
        )
        assert revoked.status_code == 200
        assert revoked.json()["status"] == "revoked"
        assert revoked.json()["revoked_at"] is not None

        # 6. Age-gate para menores sin autorización parental (GDPR Art. 8 / Ley 21.719)
        r_minor = client.post(
            "/api/v1/profile/init",
            headers=headers,
            json={"target_topic": "Matemáticas", "age": 12},
        )
        assert r_minor.status_code == 403

        # 7. Portabilidad y Supresión ARCO/ARCOP (DSAR)
        # Los servicios de dominio responden bien: la exportación y la supresión quedan completas.
        from test_privacy_orchestration import install_fake_services

        install_fake_services(monkeypatch)
        r_exp = client.get("/api/v1/privacy/export", headers=headers)
        assert r_exp.status_code == 200
        assert r_exp.json()["user_ref"] == "user-101"
        assert r_exp.json()["profile"] is not None

        r_del = client.delete("/api/v1/privacy/me", headers=headers)
        assert r_del.status_code == 200
        assert r_del.json()["status"] == "erased"
        assert r_del.json()["deleted_profile"] is True

        r_dsar = client.get("/api/v1/privacy/dsar", headers=headers)
        assert r_dsar.status_code == 200
        assert len(r_dsar.json()) >= 2

        assert client.get("/api/v1/profile/me", headers=headers).status_code == 404
