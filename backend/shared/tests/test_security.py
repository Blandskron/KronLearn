"""Tests unitarios para autenticación KronIAM (RFC 7662), APIKeyValidator y cifrado PII."""

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from kronlearn_shared.security import APIKeyValidator, AuthUser, KronIAMMock, create_auth_dependency


def test_kroniam_auth_dependency_validates_and_normalizes():
    with KronIAMMock() as kroniam:
        app = FastAPI()
        get_user = create_auth_dependency(
            server_url_provider=lambda: kroniam.server_url,
            client_id_provider=lambda: kroniam.client_id,
            client_secret_provider=lambda: kroniam.client_secret,
            resource_provider=lambda: kroniam.resource,
            issuer_provider=lambda: kroniam.issuer,
            allowed_organizations_provider=lambda: kroniam.organization,
        )

        @app.get("/me")
        def me(user: AuthUser = Depends(get_user)):
            return user.model_dump()

        client = TestClient(app)

        # Sin token -> 401
        assert client.get("/me").status_code == 401

        # Token opaco válido -> normalizado a AuthUser
        token = kroniam.issue_token("42", email="ada@kronlearn.ai", roles=["user"])
        resp = client.get("/me", headers=kroniam.bearer_headers(token))
        assert resp.status_code == 200
        assert resp.json()["user_ref"] == "42"
        assert resp.json()["scopes"] == ["user"]
        assert resp.json()["organization"] == kroniam.organization

        # Token expirado -> 401
        expired = kroniam.issue_token("42", ttl_seconds=-10)
        assert client.get("/me", headers=kroniam.bearer_headers(expired)).status_code == 401

        # Refresh token NO puede usarse como Bearer access token -> 401
        refresh_token = kroniam.issue_token("42", token_type="refresh", roles=["admin"])
        assert client.get("/me", headers=kroniam.bearer_headers(refresh_token)).status_code == 401

        # Roles múltiples normalizados correctamente
        scoped_token = kroniam.issue_token("42", roles=["instructor", "admin"])
        resp_scoped = client.get("/me", headers=kroniam.bearer_headers(scoped_token))
        assert resp_scoped.status_code == 200
        assert set(resp_scoped.json()["scopes"]) == {"instructor", "admin"}


def test_api_key_validator_rejects_arbitrary_keys():
    validator = APIKeyValidator(["secret-internal-key", None, ""])
    app = FastAPI()

    @app.post("/internal")
    def internal(key: str = Depends(validator.as_dependency())):
        return {"ok": True}

    client = TestClient(app)
    assert client.post("/internal").status_code == 401
    assert client.post("/internal", headers={"X-API-KEY": "any-random-string"}).status_code == 403
    assert client.post("/internal", headers={"X-API-KEY": "secret-internal-key"}).status_code == 200


def test_field_encryptor_and_pseudonymize_ref():
    from kronlearn_shared.security import FieldEncryptor, pseudonymize_ref

    enc = FieldEncryptor(secret="super-secret-test-key")
    cipher = enc.encrypt_text("Me siento abrumado con el tema")
    assert cipher.startswith("enc:v1:")
    assert "abrumado" not in cipher
    assert enc.decrypt_text(cipher) == "Me siento abrumado con el tema"

    p1 = pseudonymize_ref("user-101", salt="salt-a")
    p2 = pseudonymize_ref("user-101", salt="salt-a")
    p3 = pseudonymize_ref("user-101", salt="salt-b")
    assert p1.startswith("anon:")
    assert p1 == p2
    assert p1 != p3
    assert "user-101" not in p1
