"""Pruebas HTTP reales del stub RFC 7662 de KronIAM usado por los E2E HTTP de KronLearn."""

from __future__ import annotations

import time

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from kroniam_stub import KronIAMStubServer

from kronlearn_shared.security import (
    AuthUser,
    clear_kroniam_caches,
    create_auth_dependency,
    introspect_kroniam_token,
)


@pytest.fixture(autouse=True)
def _reset_caches():
    clear_kroniam_caches()
    yield
    clear_kroniam_caches()


def test_kroniam_stub_full_http_introspection_and_revocation():
    """Valida descubrimiento OIDC, introspección RFC 7662 real por HTTP, roles por organización y revocación."""
    with KronIAMStubServer() as stub:
        env = stub.env_vars(admin_subs="sub-global-admin")

        app = FastAPI()
        auth_dep = create_auth_dependency(
            server_url_provider=lambda: env["KRONIAM_SERVER_URL"],
            client_id_provider=lambda: env["KRONIAM_API_CLIENT_ID"],
            client_secret_provider=lambda: env["KRONIAM_API_CLIENT_SECRET"],
            resource_provider=lambda: env["KRONIAM_RESOURCE"],
            issuer_provider=lambda: env["KRONIAM_ISSUER"],
            allowed_organizations_provider=lambda: env["KRONIAM_ALLOWED_ORGANIZATIONS"],
            admin_subs_provider=lambda: env["KRONIAM_ADMIN_SUBS"],
            is_production_provider=lambda: True,
        )

        @app.get("/me")
        def me(user: AuthUser = Depends(auth_dep)):
            return {
                "sub": user.user_ref,
                "org": user.organization,
                "roles": user.scopes,
                "subject_type": user.subject_type,
            }

        client = TestClient(app)

        # 1) Token opaco activo de la organización permitida
        alice_token = stub.issue_token("e2e-alice", roles=["instructor", "user"])
        r = client.get("/me", headers=stub.bearer_headers(alice_token))
        assert r.status_code == 200
        assert r.json() == {
            "sub": "e2e-alice",
            "org": stub.organization,
            "roles": ["instructor", "user"],
            "subject_type": "user",
        }
        assert stub.discovery_count == 1
        assert stub.introspection_count == 1

        # 2) Segunda llamada con el mismo token usa la caché de introspección (no vuelve a consultar)
        r_cached = client.get("/me", headers=stub.bearer_headers(alice_token))
        assert r_cached.status_code == 200
        assert stub.introspection_count == 1

        # 3) Token no registrado / desconocido -> 401
        r_unknown = client.get("/me", headers=stub.bearer_headers("kroniam_e2e_unknown"))
        assert r_unknown.status_code == 401

        # 4) Token revocado antes de entrar en caché -> 401
        revoked_token = stub.issue_token("e2e-revoked")
        stub.revoke_token(revoked_token)
        assert client.get("/me", headers=stub.bearer_headers(revoked_token)).status_code == 401

        # 5) Token de vida corta: caché acotada a exp -> expira y devuelve 401
        short_token = stub.issue_token("e2e-short", ttl_seconds=1.5)
        assert client.get("/me", headers=stub.bearer_headers(short_token)).status_code == 200
        time.sleep(1.7)
        assert client.get("/me", headers=stub.bearer_headers(short_token)).status_code == 401

        # 6) Organización externa no hereda roles privilegiados
        foreign_token = stub.issue_token("e2e-foreign", organization="org-other", roles=["admin"])
        r_foreign = client.get("/me", headers=stub.bearer_headers(foreign_token))
        assert r_foreign.status_code == 200
        assert r_foreign.json()["roles"] == []

        # 7) Token de máquina (subject_type=service) rechazado en rutas humanas
        svc_token = stub.issue_token("svc-worker", subject_type="service", roles=["ops"])
        assert client.get("/me", headers=stub.bearer_headers(svc_token)).status_code == 401

        # 8) Credenciales API incorrectas -> 503 fail-closed
        clear_kroniam_caches()
        with pytest.raises(Exception) as exc:
            introspect_kroniam_token(
                alice_token,
                server_url=stub.base_url,
                client_id=stub.client_id,
                client_secret="wrong-secret",
                resource=stub.resource,
                issuer=stub.issuer,
            )
        assert exc.value.status_code == 503
