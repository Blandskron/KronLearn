"""Tests para InternalServiceClient, RBAC compuesto (KronIAM + X-API-KEY) y contratos de actividades."""

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from kronlearn_shared.contracts import (
    MIN_LESSONS_FOR_CERTIFICATE,
    MIN_QUESTIONS_PER_LEVEL,
    ActivityBatchSyncIn,
    ActivitySyncItem,
    GlossaryBatchSyncIn,
    GlossarySyncItem,
)
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.security import AuthUser, KronIAMMock, create_internal_or_admin_dependency


def test_internal_or_admin_dependency_matrix():
    with KronIAMMock() as kroniam:
        student_token = kroniam.issue_token("stu-1", roles=["student"])
        admin_token = kroniam.issue_token("adm-1", roles=["admin"])
        expired_token = kroniam.issue_token("stu-1", ttl_seconds=-10)

        dep = create_internal_or_admin_dependency(
            valid_keys_provider=lambda: ["secret-k1"],
            kroniam_config_provider=lambda: {
                "server_url": kroniam.server_url,
                "client_id": kroniam.client_id,
                "client_secret": kroniam.client_secret,
                "resource": kroniam.resource,
                "issuer": kroniam.issuer,
                "allowed_organizations": kroniam.organization,
            },
        )
        app = FastAPI()

        @app.get("/protected")
        def protected(actor: AuthUser = Depends(dep)):
            return {"user_ref": actor.user_ref, "scopes": actor.scopes}

        with TestClient(app) as client:
            assert client.get("/protected").status_code == 401
            assert client.get("/protected", headers={"X-API-KEY": "wrong"}).status_code == 403
            assert client.get("/protected", headers=kroniam.bearer_headers(student_token)).status_code == 403

            r_int = client.get("/protected", headers={"X-API-KEY": "secret-k1"})
            assert r_int.status_code == 200
            assert r_int.json()["user_ref"] == "internal-service"

            r_adm = client.get("/protected", headers=kroniam.bearer_headers(admin_token))
            assert r_adm.status_code == 200
            assert r_adm.json()["user_ref"] == "adm-1"

            # Bearer expirado + X-API-KEY válida -> permite llamada interna
            r_fallback = client.get(
                "/protected",
                headers={**kroniam.bearer_headers(expired_token), "X-API-KEY": "secret-k1"},
            )
            assert r_fallback.status_code == 200
            assert r_fallback.json()["user_ref"] == "internal-service"


def test_shared_activity_contracts_and_headers():
    assert MIN_LESSONS_FOR_CERTIFICATE == 10
    assert MIN_QUESTIONS_PER_LEVEL == 10

    batch = ActivityBatchSyncIn(
        course_id="c-1",
        topic="Finanzas Personales",
        activities=[ActivitySyncItem(level_id="l-1", title="Presupuesto", kind="practice")],
    )
    assert len(batch.activities) == 1

    gloss = GlossaryBatchSyncIn(
        course_id="c-1",
        topic="Finanzas Personales",
        terms=[GlossarySyncItem(term="Liquidez", definition="Facilidad para convertir un activo en efectivo.")],
    )
    assert gloss.terms[0].term == "Liquidez"

    headers = InternalServiceClient.build_headers(token="tok-1", api_key="key-1")
    assert headers["Authorization"] == "Bearer tok-1"
    assert headers["X-API-KEY"] == "key-1"
