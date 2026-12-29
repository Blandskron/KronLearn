"""Pruebas para cuentas de servicio/agente KronIAM 1.1.0 (client_credentials + subject_type)."""

from __future__ import annotations

import logging
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from kronlearn_shared.contracts.notifications import NotificationSendContract
from kronlearn_shared.http import InternalServiceClient, send_notification
from kronlearn_shared.privacy import ConsentChecker, create_internal_privacy_router
from kronlearn_shared.security import (
    AuthUser,
    KronIAMMock,
    ServiceTokenProvider,
    aresolve_internal_auth,
    clear_kroniam_caches,
    create_internal_or_admin_dependency,
    create_internal_service_dependency,
    extract_service_identity,
    resolve_internal_auth,
)


@pytest.fixture(autouse=True)
def _clean_caches():
    clear_kroniam_caches()
    yield
    clear_kroniam_caches()


def test_extract_service_identity_rules():
    assert extract_service_identity(AuthUser(user_ref="c1", subject_type="service", scopes=["service.levels"])) == "levels"
    assert extract_service_identity(AuthUser(user_ref="a1", subject_type="agent", scopes=["service.ops"])) == "ops"
    # Humanos jamás obtienen identidad de servicio aunque tuvieran el rol asignado.
    assert extract_service_identity(AuthUser(user_ref="u1", subject_type="person", scopes=["service.ops"])) is None
    assert extract_service_identity(AuthUser(user_ref="u1", subject_type="user", scopes=["service.ops"])) is None
    # Sin rol service.* o con múltiples roles service.* ambiguos -> None (403).
    assert extract_service_identity(AuthUser(user_ref="c1", subject_type="service", scopes=[])) is None
    assert extract_service_identity(AuthUser(user_ref="c1", subject_type="service", scopes=["admin"])) is None
    assert (
        extract_service_identity(
            AuthUser(user_ref="c1", subject_type="service", scopes=["service.levels", "service.ops"])
        )
        is None
    )


def test_service_token_provider_caches_and_invalidates_on_secret_rotation(monkeypatch):
    iam = KronIAMMock()
    iam.install(monkeypatch)
    iam.register_service_client("svc-levels-id", "secret-v1", roles=["service.levels"])

    secret = {"value": "secret-v1"}
    provider = ServiceTokenProvider(
        server_url_provider=lambda: iam.server_url,
        client_id_provider=lambda: "svc-levels-id",
        client_secret_provider=lambda: secret["value"],
        resource_provider=lambda: iam.resource,
    )

    assert provider.is_configured()
    t1 = provider.get_token(raise_on_error=True)
    t2 = provider.get_token(raise_on_error=True)
    assert t1 and t1 == t2
    assert iam.token_issue_count == 1

    # Rotación de secreto en caliente -> invalida la caché de inmediato.
    iam.register_service_client("svc-levels-id", "secret-v2", roles=["service.levels"])
    secret["value"] = "secret-v2"
    t3 = provider.get_token(raise_on_error=True)
    assert t3 and t3 != t1
    assert iam.token_issue_count == 2


def test_service_token_provider_degrades_cleanly_on_invalid_credentials(monkeypatch):
    iam = KronIAMMock()
    iam.install(monkeypatch)
    iam.register_service_client("svc-ops-id", "good-secret", roles=["service.ops"])

    bad_provider = ServiceTokenProvider(
        server_url_provider=lambda: iam.server_url,
        client_id_provider=lambda: "svc-ops-id",
        client_secret_provider=lambda: "wrong-secret",
        resource_provider=lambda: iam.resource,
    )
    assert bad_provider.get_token() is None
    with pytest.raises(RuntimeError):
        bad_provider.get_token(raise_on_error=True)


def test_internal_service_dependency_accepts_service_agent_and_api_key_and_rejects_humans(monkeypatch):
    iam = KronIAMMock()
    iam.install(monkeypatch)
    iam.register_service_client("svc-ops", "ops-sec", roles=["service.ops"], subject_type="service")
    iam.register_service_client("agt-ops", "agt-sec", roles=["service.ops"], subject_type="agent")
    iam.register_service_client("svc-levels", "lvl-sec", roles=["service.levels"], subject_type="service")
    iam.register_service_client("svc-empty", "emp-sec", roles=[], subject_type="service")

    app = FastAPI()
    dep_ops = create_internal_service_dependency(
        valid_keys_provider=lambda: "ops:legacy-key,levels:other-key",
        allowed_services_provider=lambda: ("ops",),
    )

    @app.post("/internal/ops-only")
    def ops_only(caller: str = Depends(dep_ops)):
        return {"caller": caller}

    client = TestClient(app)

    # Sin credenciales -> 401.
    assert client.post("/internal/ops-only").status_code == 401

    # Cuenta de servicio autorizada vía client_credentials -> 200.
    ops_token = ServiceTokenProvider(
        server_url_provider=lambda: iam.server_url,
        client_id_provider=lambda: "svc-ops",
        client_secret_provider=lambda: "ops-sec",
        resource_provider=lambda: iam.resource,
    ).get_token(raise_on_error=True)
    r_svc = client.post("/internal/ops-only", headers={"Authorization": f"Bearer {ops_token}"})
    assert r_svc.status_code == 200
    assert r_svc.json() == {"caller": "ops"}

    # Cuenta de agente autorizada vía client_credentials -> 200.
    agt_token = ServiceTokenProvider(
        server_url_provider=lambda: iam.server_url,
        client_id_provider=lambda: "agt-ops",
        client_secret_provider=lambda: "agt-sec",
        resource_provider=lambda: iam.resource,
    ).get_token(raise_on_error=True)
    r_agt = client.post("/internal/ops-only", headers={"Authorization": f"Bearer {agt_token}"})
    assert r_agt.status_code == 200
    assert r_agt.json() == {"caller": "ops"}

    # Servicio válido pero fuera de allowed_services -> 403.
    lvl_token = iam.issue_service_token("levels")
    assert client.post("/internal/ops-only", headers={"Authorization": f"Bearer {lvl_token}"}).status_code == 403

    # Servicio sin roles service.* -> 403.
    empty_token = iam.issue_token("svc-empty", subject_type="service", roles=[])
    assert client.post("/internal/ops-only", headers={"Authorization": f"Bearer {empty_token}"}).status_code == 403

    # Humano (person) aunque tuviera rol service.ops -> 401.
    human_token = iam.issue_token("human-1", subject_type="person", roles=["service.ops", "admin"])
    assert client.post("/internal/ops-only", headers={"Authorization": f"Bearer {human_token}"}).status_code == 401

    # Revocación inmediata del token de servicio -> 401.
    iam.revoke_token(ops_token)
    clear_kroniam_caches()
    assert client.post("/internal/ops-only", headers={"Authorization": f"Bearer {ops_token}"}).status_code == 401

    # Coexistencia progresiva con X-API-KEY -> 200 para ops y 403 para levels.
    assert client.post("/internal/ops-only", headers={"X-API-KEY": "ops:legacy-key"}).status_code == 200
    assert client.post("/internal/ops-only", headers={"X-API-KEY": "levels:other-key"}).status_code == 403


def test_internal_or_admin_dependency_accepts_kroniam_service_token(monkeypatch):
    iam = KronIAMMock()
    iam.install(monkeypatch)

    app = FastAPI()
    dep = create_internal_or_admin_dependency(
        valid_keys_provider=lambda: [],
        kroniam_config_provider=lambda: {
            "server_url": iam.server_url,
            "client_id": iam.client_id,
            "client_secret": iam.client_secret,
            "resource": iam.resource,
            "issuer": iam.issuer,
            "allowed_organizations": iam.organization,
        },
    )

    @app.post("/issue")
    def issue(user: AuthUser = Depends(dep)):
        return {"sub": user.user_ref, "subject_type": user.subject_type}

    client = TestClient(app)
    svc_token = iam.issue_service_token("levels")
    r_ok = client.post("/issue", headers={"Authorization": f"Bearer {svc_token}"})
    assert r_ok.status_code == 200
    assert r_ok.json()["subject_type"] == "service"

    no_role_svc = iam.issue_token("svc-bare", subject_type="service", roles=[])
    assert client.post("/issue", headers={"Authorization": f"Bearer {no_role_svc}"}).status_code == 403


def test_privacy_router_accepts_kroniam_service_bearer_and_rejects_humans(monkeypatch, caplog):
    iam = KronIAMMock()
    iam.install(monkeypatch)

    class DummyDB:
        def commit(self):
            return None

        def rollback(self):
            return None

    app = FastAPI()
    app.include_router(
        create_internal_privacy_router(
            service="demo",
            get_db=lambda: DummyDB(),
            export_user_data=lambda _db, _u: {"items": []},
            erase_user_data=lambda _db, _u: {"items": 1},
            internal_keys_provider=lambda: "",
        ),
        prefix="/api/v1/demo",
    )
    client = TestClient(app)

    svc_token = iam.issue_service_token("profile")
    with caplog.at_level(logging.INFO, logger="kronlearn.privacy"):
        resp = client.delete("/api/v1/demo/internal/privacy/erasure/u-9", headers={"Authorization": f"Bearer {svc_token}"})
    assert resp.status_code == 200
    assert resp.json() == {"service": "demo", "deleted": {"items": 1}}
    assert "caller=profile" in caplog.text and "u-9" not in caplog.text

    human_token = iam.issue_token("u-9", subject_type="person", roles=["admin", "service.profile"])
    assert (
        client.delete("/api/v1/demo/internal/privacy/erasure/u-9", headers={"Authorization": f"Bearer {human_token}"}).status_code
        == 401
    )


@pytest.mark.asyncio
async def test_resolve_internal_auth_consent_checker_and_send_notification_prefer_kroniam_service_token(monkeypatch):
    iam = KronIAMMock()
    iam.install(monkeypatch)
    iam.register_service_client("svc-gamif", "gamif-sec", roles=["service.gamification"])
    monkeypatch.setenv("KRONIAM_SERVICE_CLIENT_ID", "svc-gamif")
    monkeypatch.setenv("KRONIAM_SERVICE_CLIENT_SECRET", "gamif-sec")

    bearer, api_key = resolve_internal_auth("gamification:static-key", "gamification")
    assert bearer and api_key is None
    abearer, aapi_key = await aresolve_internal_auth("gamification:static-key", "gamification")
    assert abearer == bearer and aapi_key is None

    # ConsentChecker usa el Bearer de servicio cuando KRONIAM_SERVICE_CLIENT_* está configurado.
    checker = ConsentChecker(profile_base_url=lambda: "http://profile:8001", api_key=lambda: None)
    fake_resp = MagicMock(status_code=200, json=lambda: {"user_ref": "u1", "policy_version": "1", "granted": ["affective_coaching"]})
    with patch.object(checker._client._get_client(), "get", new=AsyncMock(return_value=fake_resp)) as mock_get:
        assert await checker.has("u1", "affective_coaching") is True
        sent_headers = mock_get.call_args.kwargs["headers"]
        assert sent_headers["Authorization"] == f"Bearer {bearer}"
        assert "X-API-KEY" not in sent_headers
    await checker.aclose()

    # send_notification envía Bearer cuando se pasa token.
    http_client = InternalServiceClient()
    notif_resp = MagicMock(status_code=201, content=b'{"id": 1}', json=lambda: {"id": 1}, headers={})
    with patch.object(http_client._get_client(), "post", new=AsyncMock(return_value=notif_resp)) as mock_post:
        res = await send_notification(
            http_client,
            "http://notifications:8005",
            NotificationSendContract(
                user_ref="u1",
                type="badge_awarded",
                payload={"message": "Nuevo rango"},
                idempotency_key="badge:1",
            ),
            token=bearer,
        )
        assert res.ok is True
        assert mock_post.call_args.kwargs["headers"]["Authorization"] == f"Bearer {bearer}"
    await http_client.aclose()
