"""learner-profile: onboarding con consentimiento, diagnóstico completo, rectificación, límites y auditoría."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

INTERNAL_KEYS = "profile:profile-secret,ops:ops-secret,coaching:coaching-secret,certificates:cert-secret"
PRIVATE_KEYS: dict[str, str] = {}


def _make_rsa() -> tuple[str, str]:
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


def token_for(user_ref: str) -> str:
    return jwt.encode(
        {"sub": user_ref, "exp": datetime.now(timezone.utc) + timedelta(minutes=10)},
        PRIVATE_KEYS["current"],
        algorithm="RS256",
    )


def bearer(user_ref: str = "user-101") -> dict[str, str]:
    return {"Authorization": f"Bearer {token_for(user_ref)}"}


def _build_test_app(tmp_path, monkeypatch, **env: str):
    priv_pem, pub_pem = _make_rsa()
    PRIVATE_KEYS["current"] = priv_pem
    pem_file = tmp_path / "jwt_public.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")

    base_env = {
        "DATABASE_URL": "sqlite:///:memory:",
        "JWT_PUBLIC_KEY_PATH": str(pem_file),
        "INTERNAL_API_KEYS": INTERNAL_KEYS,
        "LLM_PROVIDER": "deterministic",
        "LLM_FALLBACK_CHAIN": "deterministic",
        "LLM_API_KEY": "",
        "GROQ_API_KEY": "",
        "CORS_ALLOW_ORIGINS": "http://localhost:4200",
        "PII_PSEUDONYM_SALT": "test-salt",
        **env,
    }
    for key, value in base_env.items():
        monkeypatch.setenv(key, value)

    from kronlearn_shared.security import load_public_key_cached

    from app.core.config import get_settings
    from app.core.rate_limit import reset_rate_limits

    get_settings.cache_clear()
    load_public_key_cached.cache_clear()
    reset_rate_limits()

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    import app.db.session as session_mod
    import app.models.profile  # noqa: F401

    session_mod.engine = engine
    session_mod.SessionLocal = TestingSessionLocal
    session_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    return app, token_for("user-101")


def grant(client, purpose: str, user: str = "user-101"):
    version = client.get("/api/v1/privacy/notice").json()["policy_version"]
    return client.post(
        "/api/v1/privacy/consents", json={"purpose": purpose, "policy_version": version}, headers=bearer(user)
    )


INIT = {
    "full_name": "Ana Pérez",
    "country": "Chile",
    "age": 28,
    "target_topic": "Python para análisis de datos",
    "learning_goals": ["Automatizar reportes"],
    "prior_knowledge_level": "beginner",
    "pace": "moderate",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    app, _ = _build_test_app(tmp_path, monkeypatch)
    with TestClient(app) as c:
        yield c


def test_onboarding_requires_consent_full_answers_and_explicit_restart(client):
    h = bearer()
    r = client.post("/api/v1/profile/init", json=INIT, headers=h)
    assert r.status_code == 403 and r.json()["detail"]["code"] == "consent_required"

    assert grant(client, "educational_profiling").status_code == 201
    r = client.post("/api/v1/profile/init", json=INIT, headers=h)
    assert r.status_code == 201
    body = r.json()
    assert body["learner_profile"]["status"] == "draft"
    assert body["learner_profile"]["age"] is None and body["learner_profile"]["age_band"] == "adult"
    scenarios = body["scenarios"]
    assert len(scenarios) == 3

    me = client.get("/api/v1/profile/me", headers=h).json()
    assert me["status"] == "draft"
    resume = client.get("/api/v1/profile/me/diagnostic", headers=h).json()
    assert [s["id"] for s in resume["scenarios"]] == [s["id"] for s in scenarios]

    partial = [{"scenario_id": scenarios[0]["id"], "selected_option": "B"}]
    r = client.post("/api/v1/profile/answers", json={"answers": partial}, headers=h)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "incomplete_diagnostic"
    repeated = partial * 3
    assert client.post("/api/v1/profile/answers", json={"answers": repeated}, headers=h).status_code == 422

    answers = [{"scenario_id": s["id"], "selected_option": "option_b"} for s in scenarios]
    r = client.post("/api/v1/profile/answers", json={"answers": answers}, headers=h)
    assert r.status_code == 200
    profile = r.json()["learner_profile"]
    assert profile["status"] == "diagnosed"
    assert profile["cognitive_profile"]["learning_style"] == "kinesthetic"
    assert "outbox_event_id" not in r.json()
    assert client.post("/api/v1/profile/answers", json={"answers": answers}, headers=h).status_code == 409
    assert client.get("/api/v1/profile/me/diagnostic", headers=h).json() == {"status": "diagnosed", "scenarios": []}

    r = client.post("/api/v1/profile/init", json=INIT, headers=h)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "profile_exists"
    r = client.post("/api/v1/profile/init?restart=true", json=INIT, headers=h)
    assert r.status_code == 201 and r.json()["learner_profile"]["status"] == "draft"


def test_minimum_age_and_input_validation(client):
    grant(client, "educational_profiling")
    h = bearer()
    r = client.post("/api/v1/profile/init", json={**INIT, "age": 12}, headers=h)
    assert r.status_code == 403 and r.json()["detail"]["code"] == "minimum_age"
    assert client.post("/api/v1/profile/init", json={**INIT, "age": None}, headers=h).status_code == 422
    assert client.post("/api/v1/profile/init", json={**INIT, "user_ref": "otro"}, headers=h).status_code == 422
    assert client.post("/api/v1/profile/init", json={**INIT, "learning_goals": ["x" * 201]}, headers=h).status_code == 422
    assert client.get("/api/v1/profile/me", headers=h).status_code == 404
    assert client.get("/api/v1/profile/me").status_code == 401


def test_rectification_keeps_diagnostic_and_summary_is_minimal(client):
    grant(client, "educational_profiling")
    h = bearer()
    scenarios = client.post("/api/v1/profile/init", json=INIT, headers=h).json()["scenarios"]
    answers = [{"scenario_id": s["id"], "selected_option": "A"} for s in scenarios]
    client.post("/api/v1/profile/answers", json={"answers": answers}, headers=h)

    r = client.patch("/api/v1/profile/me", json={"target_topic": "Estadística", "pace": "intensive"}, headers=h)
    assert r.status_code == 200
    assert r.json()["target_topic"] == "Estadística" and r.json()["status"] == "diagnosed"
    assert r.json()["cognitive_profile"]["learning_style"] == "reading_writing"
    assert client.patch("/api/v1/profile/me", json={}, headers=h).status_code == 422
    assert client.patch("/api/v1/profile/me", json={"age": 40}, headers=h).status_code == 422

    summary = client.get("/api/v1/profile/me/summary", headers=h).json()
    assert summary["target_topic"] == "Estadística" and summary["pace"] == "intensive"
    assert summary["status"] == "diagnosed" and "age" not in summary and "age_band" not in summary


def test_consents_catalog_versions_idempotency_and_revocation(client):
    h = bearer()
    notice = client.get("/api/v1/privacy/notice").json()
    assert {p["id"] for p in notice["purposes"]} == {
        "educational_profiling",
        "ai_external_processing",
        "affective_coaching",
    }
    assert [p["id"] for p in notice["purposes"] if p["required"]] == ["educational_profiling"]

    bad = {"purpose": "marketing", "policy_version": notice["policy_version"]}
    assert client.post("/api/v1/privacy/consents", json=bad, headers=h).status_code == 422
    old = {"purpose": "affective_coaching", "policy_version": "2020.1"}
    r = client.post("/api/v1/privacy/consents", json=old, headers=h)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "policy_outdated"

    assert grant(client, "affective_coaching").status_code == 201
    assert grant(client, "affective_coaching").status_code == 200  # sin duplicados
    assert len(client.get("/api/v1/privacy/consents", headers=h).json()) == 1
    assert client.get("/api/v1/privacy/consents/status", headers=h).json()["granted"] == ["affective_coaching"]

    revoke = {"purpose": "affective_coaching"}
    assert client.post("/api/v1/privacy/consents/revoke", json=revoke, headers=h).json()["status"] == "revoked"
    r = client.post("/api/v1/privacy/consents/revoke", json=revoke, headers=h)
    assert r.status_code == 404 and r.json()["detail"]["code"] == "consent_not_found"


def test_internal_consent_status_is_restricted_to_authorized_services(client):
    grant(client, "educational_profiling", user="u-7")
    url = "/api/v1/privacy/internal/consents/u-7"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=bearer("u-7")).status_code == 401
    assert client.get(url, headers={"X-API-KEY": "certificates:cert-secret"}).status_code == 403
    r = client.get(url, headers={"X-API-KEY": "coaching:coaching-secret"})
    assert r.status_code == 200 and r.json()["granted"] == ["educational_profiling"]


def test_diagnostic_uses_local_models_without_external_ai_consent(client, monkeypatch):
    from app.services.profile_service import ProfileAIService

    seen: list[bool] = []
    original = ProfileAIService._gateway  # staticmethod: el acceso por la clase devuelve la función

    def _spy(*, external_allowed):
        seen.append(external_allowed)
        return original(external_allowed=external_allowed)

    monkeypatch.setattr(ProfileAIService, "_gateway", staticmethod(_spy))
    grant(client, "educational_profiling")
    client.post("/api/v1/profile/init", json=INIT, headers=bearer())
    grant(client, "ai_external_processing")
    client.post("/api/v1/profile/init?restart=true", json=INIT, headers=bearer())
    assert seen == [False, True]


def test_init_is_rate_limited(tmp_path, monkeypatch):
    app, _ = _build_test_app(tmp_path, monkeypatch, RATE_LIMIT_PROFILE_INIT_PER_HOUR="2")
    with TestClient(app) as client:
        grant(client, "educational_profiling")
        h = bearer()
        assert client.post("/api/v1/profile/init", json=INIT, headers=h).status_code == 201
        assert client.post("/api/v1/profile/init", json=INIT, headers=h).status_code == 201  # sigue en draft
        r = client.post("/api/v1/profile/init", json=INIT, headers=h)
        assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0


def test_audit_log_is_pseudonymized_and_metrics_are_exposed(client):
    grant(client, "educational_profiling")
    client.post("/api/v1/profile/init", json=INIT, headers=bearer())

    import app.db.session as session_mod
    from app.models.profile import PrivacyAuditLogRecord

    with session_mod.SessionLocal() as db:
        rows = db.scalars(select(PrivacyAuditLogRecord)).all()
    assert {r.action for r in rows} >= {"consent.granted", "profile.created"}
    assert all(r.actor_ref_hash.startswith("anon:") and "user-101" not in r.actor_ref_hash for r in rows)

    text = client.get("/metrics").text
    assert "kronlearn_profile_started_total" in text
    assert 'kronlearn_profile_consent_changes_total{purpose="educational_profiling",action="granted"}' in text
    assert "user-101" not in text


def test_name_and_country_are_encrypted_at_rest_and_readable_in_export(tmp_path, monkeypatch):
    from test_privacy_orchestration import install_fake_services

    app, _ = _build_test_app(tmp_path, monkeypatch, PII_ENCRYPTION_KEY="clave-de-prueba-suficientemente-larga")
    with TestClient(app) as client:
        grant(client, "educational_profiling")
        client.post("/api/v1/profile/init", json=INIT, headers=bearer())

        import app.db.session as session_mod
        from app.models.profile import LearnerProfileRecord

        with session_mod.SessionLocal() as db:
            record = db.scalar(select(LearnerProfileRecord))
            assert record.full_name != "Ana Pérez" and record.country != "Chile"
            assert record.age is None

        install_fake_services(monkeypatch)
        exported = client.get("/api/v1/privacy/export", headers=bearer()).json()
        assert exported["profile"]["full_name"] == "Ana Pérez"
        assert exported["profile"]["country"] == "Chile"
        assert exported["profile"]["age_band"] == "adult" and "age" not in exported["profile"]
        assert {c["purpose"] for c in exported["consents"]} == {"educational_profiling"}


def test_provider_exposes_registered_routes_with_shared_models(client):
    """Contrato: cada ruta de PROFILE_ENDPOINTS existe con su método y el modelo compartido."""
    from kronlearn_shared.contracts import PROFILE_ENDPOINTS

    expected = {"me": "LearnerProfile", "summary_me": "ProfileSummaryContract", "consent_status": "ConsentStatusContract"}
    assert set(expected) == set(PROFILE_ENDPOINTS)
    paths = client.app.openapi()["paths"]
    for name, (method, path) in PROFILE_ENDPOINTS.items():
        operation = paths.get(path, {}).get(method.lower())
        assert operation is not None, f"learner-profile no expone {method} {path}"
        schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
        assert schema["$ref"].rsplit("/", 1)[-1] == expected[name]
