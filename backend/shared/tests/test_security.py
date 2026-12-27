"""Tests unitarios para JWT RS256 y APIKeyValidator."""

from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from kronlearn_shared.security import APIKeyValidator, AuthUser, create_jwt_dependency


def _generate_rsa_pair() -> tuple[str, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv_pem, pub_pem


def test_jwt_dependency_validates_and_normalizes():
    priv_pem, pub_pem = _generate_rsa_pair()
    app = FastAPI()
    get_user = create_jwt_dependency(public_key_pem=pub_pem)

    @app.get("/me")
    def me(user: AuthUser = Depends(get_user)):
        return user.model_dump()

    client = TestClient(app)

    # Sin token -> 401
    assert client.get("/me").status_code == 401

    # Token válido con user_id (sin sub) -> normalizado a user_ref
    token = jwt.encode(
        {
            "user_id": 42,
            "email": "ada@kronlearn.ai",
            "groups": ["user"],
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        priv_pem,
        algorithm="RS256",
    )
    resp = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["user_ref"] == "42"
    assert resp.json()["scopes"] == ["user"]

    # Token expirado -> 401
    expired = jwt.encode(
        {"sub": "42", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        priv_pem,
        algorithm="RS256",
    )
    assert client.get("/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    # Refresh token NO puede usarse como Bearer access token -> 401
    refresh_token = jwt.encode(
        {
            "sub": "42",
            "user_id": 42,
            "token_type": "refresh",
            "groups": ["admin"],
            "exp": datetime.now(timezone.utc) + timedelta(days=7),
        },
        priv_pem,
        algorithm="RS256",
    )
    assert client.get("/me", headers={"Authorization": f"Bearer {refresh_token}"}).status_code == 401

    # Scope/role singular y múltiple normalizados correctamente
    scoped_token = jwt.encode(
        {
            "sub": "42",
            "token_type": "access",
            "scope": "read write",
            "role": "admin",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        priv_pem,
        algorithm="RS256",
    )
    resp_scoped = client.get("/me", headers={"Authorization": f"Bearer {scoped_token}"})
    assert resp_scoped.status_code == 200
    assert set(resp_scoped.json()["scopes"]) == {"read", "write", "admin"}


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


def test_field_encryptor_and_pseudonymize_ref(monkeypatch):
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
