"""Pruebas de integración y seguridad para la verificación de tokens KronIAM (RFC 7662)."""

import time
from unittest.mock import MagicMock, patch

import httpx
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from kronlearn_shared.security import (
    AuthUser,
    clear_kroniam_caches,
    create_auth_dependency,
    create_internal_or_admin_dependency,
    create_kroniam_dependency,
    introspect_kroniam_token,
)

DISCOVERY_DOC = {
    "issuer": "http://localhost:8080",
    "introspection_endpoint": "http://kroniam:8000/oauth/introspect",
}


def _mock_response(json_data: dict, status_code: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data
    resp.raise_for_status = MagicMock()
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=resp
        )
    return resp


@pytest.fixture(autouse=True)
def _clean_caches():
    clear_kroniam_caches()
    yield
    clear_kroniam_caches()


def test_introspect_valid_token_and_caches_response():
    payload = {
        "active": True,
        "sub": "550e8400-e29b-41d4-a716-446655440000",
        "organization": "org-123",
        "roles": ["admin", "instructor"],
        "aud": ["http://localhost:4200"],
        "iss": "http://localhost:8080",
        "email": "ada@example.org",
        "name": "Ada",
        "exp": int(time.time()) + 300,
    }
    with (
        patch("kronlearn_shared.security.kroniam.httpx.get", return_value=_mock_response(DISCOVERY_DOC)) as mock_get,
        patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(payload)) as mock_post,
    ):
        user1 = introspect_kroniam_token(
            "opaque-token-1",
            server_url="http://kroniam:8000",
            client_id="api-client",
            client_secret="api-secret",
            resource="http://localhost:4200",
            issuer="http://localhost:8080",
        )
        user2 = introspect_kroniam_token(
            "opaque-token-1",
            server_url="http://kroniam:8000",
            client_id="api-client",
            client_secret="api-secret",
            resource="http://localhost:4200",
            issuer="http://localhost:8080",
        )

    assert user1.user_ref == "550e8400-e29b-41d4-a716-446655440000"
    assert user1.organization == "org-123"
    assert user1.subject_type == "user"
    assert user1.has_any_role(["admin"])
    assert user1.has_any_role(["instructor"])
    assert user2.user_ref == user1.user_ref
    assert mock_get.call_count == 1
    assert mock_post.call_count == 1


@pytest.mark.parametrize(
    "bad_payload,expected_fragment",
    [
        ({"active": False}, "expirado o inválido"),
        ({"active": True, "sub": "u1", "aud": ["http://localhost:4200"], "iss": "http://localhost:8080", "exp": int(time.time()) - 10}, "expirado"),
        ({"active": True, "sub": "u1", "aud": ["http://other-app"], "iss": "http://localhost:8080"}, "no válido para esta API"),
        ({"active": True, "sub": "u1", "aud": ["http://localhost:4200"], "iss": "http://evil"}, "Emisor"),
        ({"active": True, "sub": "u1", "aud": ["http://localhost:4200"]}, "Emisor"),
        ({"active": True, "sub": "", "aud": ["http://localhost:4200"], "iss": "http://localhost:8080"}, "sub"),
        ({"active": True, "sub": "svc-1", "subject_type": "service", "aud": ["http://localhost:4200"], "iss": "http://localhost:8080"}, "servicio o agente"),
        ({"active": True, "sub": "agt-1", "subject_type": "agent", "aud": ["http://localhost:4200"], "iss": "http://localhost:8080"}, "servicio o agente"),
    ],
)
def test_introspect_rejects_invalid_tokens(bad_payload, expected_fragment):
    with (
        patch("kronlearn_shared.security.kroniam.httpx.get", return_value=_mock_response(DISCOVERY_DOC)),
        patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(bad_payload)),
    ):
        with pytest.raises(Exception) as exc:
            introspect_kroniam_token(
                "bad-token",
                server_url="http://kroniam:8000",
                client_id="api-client",
                client_secret="api-secret",
                resource="http://localhost:4200",
                issuer="http://localhost:8080",
            )
    assert exc.value.status_code == 401
    assert expected_fragment in exc.value.detail


def test_organization_scoped_roles_prevent_cross_org_escalation_and_admin_subs_work():
    """Roles de una organización externa no otorgan privilegios; admin_subs opera por sub inmutable."""
    base_exp = int(time.time()) + 300
    foreign_org_admin = {
        "active": True,
        "sub": "sub-foreign",
        "organization": "org-evil",
        "roles": ["admin", "instructor"],
        "aud": ["http://localhost:4200"],
        "iss": "http://localhost:8080",
        "exp": base_exp,
    }
    trusted_org_instructor = {
        "active": True,
        "sub": "sub-trusted",
        "organization": "org-kronlearn",
        "roles": ["instructor"],
        "aud": ["http://localhost:4200"],
        "iss": "http://localhost:8080",
        "exp": base_exp,
    }
    no_org_roles = {
        "active": True,
        "sub": "sub-global-admin",
        "roles": ["admin"],
        "aud": ["http://localhost:4200"],
        "iss": "http://localhost:8080",
        "exp": base_exp,
    }

    with patch("kronlearn_shared.security.kroniam.httpx.get", return_value=_mock_response(DISCOVERY_DOC)):
        with patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(foreign_org_admin)):
            user_foreign = introspect_kroniam_token(
                "tok-foreign",
                server_url="http://kroniam:8000",
                client_id="api",
                client_secret="sec",
                resource="http://localhost:4200",
                issuer="http://localhost:8080",
                allowed_organizations="org-kronlearn",
            )
        assert user_foreign.user_ref == "sub-foreign"
        assert user_foreign.organization == "org-evil"
        assert user_foreign.scopes == []
        assert not user_foreign.has_any_role(["admin", "instructor"])

        with patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(trusted_org_instructor)):
            user_trusted = introspect_kroniam_token(
                "tok-trusted",
                server_url="http://kroniam:8000",
                client_id="api",
                client_secret="sec",
                resource="http://localhost:4200",
                issuer="http://localhost:8080",
                allowed_organizations="org-kronlearn",
            )
        assert user_trusted.scopes == ["instructor"]
        assert user_trusted.has_any_role(["instructor"])

        with patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(no_org_roles)):
            user_no_org = introspect_kroniam_token(
                "tok-no-org",
                server_url="http://kroniam:8000",
                client_id="api",
                client_secret="sec",
                resource="http://localhost:4200",
                issuer="http://localhost:8080",
                allowed_organizations="org-kronlearn",
                admin_subs="sub-global-admin",
            )
        # Sin organization los roles del token se ignoran, pero admin_subs otorga admin global por sub.
        assert user_no_org.scopes == ["admin"]
        assert user_no_org.has_any_role(["admin"])


def test_introspect_allows_service_subject_when_explicitly_enabled():
    payload = {
        "active": True,
        "sub": "client-worker-1",
        "subject_type": "service",
        "organization": "org-kronlearn",
        "roles": ["ops"],
        "aud": ["http://localhost:4200"],
        "iss": "http://localhost:8080",
        "exp": int(time.time()) + 300,
    }
    with (
        patch("kronlearn_shared.security.kroniam.httpx.get", return_value=_mock_response(DISCOVERY_DOC)),
        patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(payload)),
    ):
        svc_user = introspect_kroniam_token(
            "tok-svc",
            server_url="http://kroniam:8000",
            client_id="api",
            client_secret="sec",
            resource="http://localhost:4200",
            issuer="http://localhost:8080",
            allow_service_subjects=True,
        )
    assert svc_user.subject_type == "service"
    assert svc_user.user_ref == "client-worker-1"
    assert svc_user.scopes == ["ops"]


def test_introspect_missing_config_returns_503():
    with pytest.raises(Exception) as exc:
        introspect_kroniam_token(
            "tok",
            server_url="",
            client_id="",
            client_secret="",
        )
    assert exc.value.status_code == 503


def test_introspect_rejected_api_credentials_returns_503():
    with (
        patch("kronlearn_shared.security.kroniam.httpx.get", return_value=_mock_response(DISCOVERY_DOC)),
        patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response({}, status_code=401)),
    ):
        with pytest.raises(Exception) as exc:
            introspect_kroniam_token(
                "tok",
                server_url="http://kroniam:8000",
                client_id="bad-client",
                client_secret="bad-secret",
            )
    assert exc.value.status_code == 503


def test_create_kroniam_dependency_and_auth_in_prod():
    app = FastAPI()
    dep_strict = create_kroniam_dependency(
        server_url_provider=lambda: "http://kroniam:8000",
        client_id_provider=lambda: "api",
        client_secret_provider=lambda: "secret",
        resource_provider=lambda: "http://localhost:4200",
    )
    dep_prod = create_auth_dependency(
        server_url_provider=lambda: "",
        client_id_provider=lambda: "",
        client_secret_provider=lambda: "",
        public_key_path_provider=lambda: "/nonexistent/key.pem",
        is_production_provider=lambda: True,
    )

    @app.get("/strict")
    def strict(user: AuthUser = Depends(dep_strict)):
        return {"user_ref": user.user_ref, "org": user.organization, "roles": user.scopes}

    @app.get("/prod")
    def prod(user: AuthUser = Depends(dep_prod)):
        return {"user_ref": user.user_ref}

    client = TestClient(app)
    assert client.get("/strict").status_code == 401
    assert client.get("/prod", headers={"Authorization": "Bearer any"}).status_code == 503

    payload = {
        "active": True,
        "sub": "user-uuid-1",
        "organization": "org-a",
        "roles": ["user"],
        "aud": ["http://localhost:4200"],
        "exp": int(time.time()) + 60,
    }
    with (
        patch("kronlearn_shared.security.kroniam.httpx.get", return_value=_mock_response(DISCOVERY_DOC)),
        patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(payload)),
    ):
        resp = client.get("/strict", headers={"Authorization": "Bearer valid-tok"})
    assert resp.status_code == 200
    assert resp.json() == {"user_ref": "user-uuid-1", "org": "org-a", "roles": ["user"]}


def test_internal_or_admin_dependency_with_kroniam():
    app = FastAPI()
    dep = create_internal_or_admin_dependency(
        valid_keys_provider=lambda: ["levels:secret-key"],
        kroniam_config_provider=lambda: {
            "server_url": "http://kroniam:8000",
            "client_id": "api",
            "client_secret": "secret",
            "resource": "http://localhost:4200",
            "allowed_organizations": "org-kronlearn",
        },
    )

    @app.get("/internal")
    def internal(user: AuthUser = Depends(dep)):
        return {"user_ref": user.user_ref, "scopes": user.scopes}

    client = TestClient(app)
    assert client.get("/internal", headers={"X-API-KEY": "levels:secret-key"}).status_code == 200

    student_payload = {
        "active": True,
        "sub": "student-1",
        "organization": "org-kronlearn",
        "roles": ["user"],
        "aud": ["http://localhost:4200"],
        "exp": int(time.time()) + 60,
    }
    foreign_admin_payload = {
        "active": True,
        "sub": "foreign-admin",
        "organization": "org-other",
        "roles": ["admin"],
        "aud": ["http://localhost:4200"],
        "exp": int(time.time()) + 60,
    }
    admin_payload = {
        "active": True,
        "sub": "admin-1",
        "organization": "org-kronlearn",
        "roles": ["admin"],
        "aud": ["http://localhost:4200"],
        "exp": int(time.time()) + 60,
    }
    with (
        patch("kronlearn_shared.security.kroniam.httpx.get", return_value=_mock_response(DISCOVERY_DOC)),
        patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(student_payload)),
    ):
        assert client.get("/internal", headers={"Authorization": "Bearer stu"}).status_code == 403

    with (
        patch("kronlearn_shared.security.kroniam.httpx.get", return_value=_mock_response(DISCOVERY_DOC)),
        patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(foreign_admin_payload)),
    ):
        assert client.get("/internal", headers={"Authorization": "Bearer foreign"}).status_code == 403

    with (
        patch("kronlearn_shared.security.kroniam.httpx.get", return_value=_mock_response(DISCOVERY_DOC)),
        patch("kronlearn_shared.security.kroniam.httpx.post", return_value=_mock_response(admin_payload)),
    ):
        resp = client.get("/internal", headers={"Authorization": "Bearer adm"})
        assert resp.status_code == 200
        assert resp.json()["user_ref"] == "admin-1"
