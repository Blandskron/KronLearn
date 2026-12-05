"""Router interno de privacidad: autenticación por servicio, transacción e idempotencia."""

import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from kronlearn_shared.privacy import create_internal_privacy_router


class FakeSession:
    def __init__(self):
        self.rows = {"notes": {"u-1": 2, "u-2": 1}}
        self.pending: dict[str, int] | None = None
        self.commits = 0
        self.rollbacks = 0
        self.fail = False

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


@pytest.fixture
def setup():
    db = FakeSession()
    keys = {"value": "profile:secret,levels:other"}

    def export(session, user_ref):
        return {"notes": [{"n": i} for i in range(session.rows["notes"].get(user_ref, 0))]}

    def erase(session, user_ref):
        if session.fail:
            raise RuntimeError("fallo de BD")
        return {"notes": session.rows["notes"].pop(user_ref, 0)}

    app = FastAPI()
    app.include_router(
        create_internal_privacy_router(
            service="demo",
            get_db=lambda: db,
            export_user_data=export,
            erase_user_data=erase,
            internal_keys_provider=lambda: keys["value"],
        ),
        prefix="/api/v1/demo",
    )
    return TestClient(app, raise_server_exceptions=False), db, keys


def test_requires_internal_key(setup):
    client, _, keys = setup
    assert client.get("/api/v1/demo/internal/privacy/export/u-1").status_code == 401
    assert client.get("/api/v1/demo/internal/privacy/export/u-1", headers={"X-API-KEY": "x"}).status_code == 403
    keys["value"] = ""
    assert (
        client.get("/api/v1/demo/internal/privacy/export/u-1", headers={"X-API-KEY": "profile:secret"}).status_code
        == 503
    )


def test_export_wraps_service_data(setup):
    client, _, _ = setup
    body = client.get("/api/v1/demo/internal/privacy/export/u-1", headers={"X-API-KEY": "profile:secret"}).json()
    assert body["service"] == "demo" and body["user_ref"] == "u-1" and body["exported_at"]
    assert body["notes"] == [{"n": 0}, {"n": 1}]


def test_erasure_commits_and_is_idempotent(setup, caplog):
    client, db, _ = setup
    headers = {"X-API-KEY": "profile:secret"}
    with caplog.at_level(logging.INFO, logger="kronlearn.privacy"):
        first = client.delete("/api/v1/demo/internal/privacy/erasure/u-1", headers=headers)
    assert first.status_code == 200
    assert first.json() == {"service": "demo", "deleted": {"notes": 2}}
    assert db.commits == 1
    assert "caller=profile" in caplog.text and "u-1" not in caplog.text  # auditoría sin identificador

    again = client.delete("/api/v1/demo/internal/privacy/erasure/u-1", headers=headers)
    assert again.json() == {"service": "demo", "deleted": {"notes": 0}}
    assert db.rows["notes"] == {"u-2": 1}


def test_erasure_failure_rolls_back(setup):
    client, db, _ = setup
    db.fail = True
    r = client.delete("/api/v1/demo/internal/privacy/erasure/u-1", headers={"X-API-KEY": "profile:secret"})
    assert r.status_code == 500
    assert db.rollbacks == 1 and db.commits == 0


def test_user_ref_length_is_bounded(setup):
    client, _, _ = setup
    r = client.get("/api/v1/demo/internal/privacy/export/" + "a" * 129, headers={"X-API-KEY": "profile:secret"})
    assert r.status_code == 422
