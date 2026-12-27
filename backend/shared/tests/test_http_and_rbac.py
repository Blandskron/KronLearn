"""Tests para InternalServiceClient, RBAC compuesto y contratos compartidos de actividades."""

from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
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
from kronlearn_shared.security import AuthUser, create_internal_or_admin_dependency, load_public_key_cached


def test_internal_or_admin_dependency_matrix(tmp_path):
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
    pem_file = tmp_path / "pub.pem"
    pem_file.write_text(pub_pem, encoding="utf-8")
    load_public_key_cached.cache_clear()

    student_jwt = jwt.encode(
        {"sub": "stu-1", "scopes": ["student"], "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        priv_pem,
        algorithm="RS256",
    )
    admin_jwt = jwt.encode(
        {"sub": "adm-1", "scopes": ["admin"], "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        priv_pem,
        algorithm="RS256",
    )

    dep = create_internal_or_admin_dependency(
        public_key_path_provider=lambda: str(pem_file),
        valid_keys_provider=lambda: ["secret-k1"],
    )
    app = FastAPI()

    @app.get("/protected")
    def protected(actor: AuthUser = Depends(dep)):
        return {"user_ref": actor.user_ref, "scopes": actor.scopes}

    with TestClient(app) as client:
        assert client.get("/protected").status_code == 401
        assert client.get("/protected", headers={"X-API-KEY": "wrong"}).status_code == 403
        assert client.get("/protected", headers={"Authorization": f"Bearer {student_jwt}"}).status_code == 403

        r_int = client.get("/protected", headers={"X-API-KEY": "secret-k1"})
        assert r_int.status_code == 200
        assert r_int.json()["user_ref"] == "internal-service"

        r_adm = client.get("/protected", headers={"Authorization": f"Bearer {admin_jwt}"})
        assert r_adm.status_code == 200
        assert r_adm.json()["user_ref"] == "adm-1"

        # Bearer expirado + X-API-KEY válida -> permite llamada interna
        expired_jwt = jwt.encode(
            {"sub": "stu-1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
            priv_pem,
            algorithm="RS256",
        )
        r_fallback = client.get(
            "/protected",
            headers={"Authorization": f"Bearer {expired_jwt}", "X-API-KEY": "secret-k1"},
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
