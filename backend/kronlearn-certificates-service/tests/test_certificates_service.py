"""Tests de healthcheck, emisión, verificación y /certificates/me para Certificates."""

from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def test_certificates_health_issue_verify_and_me(monkeypatch):
    monkeypatch.setenv("APP_BASE_URL", "http://localhost:8008")
    from app.core.config import get_settings

    get_settings.cache_clear()

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    import app.core.database as db_mod
    from app.models.certificate import Certificate  # noqa: F401

    db_mod.engine = engine
    db_mod.SessionLocal = TestingSessionLocal
    db_mod.Base.metadata.create_all(bind=engine)

    from app.main import app

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "user-77"}):
            r_issue = client.post(
                "/certificates/",
                headers={"Authorization": "Bearer fake-token"},
                json={"student_name": "Ada Lovelace", "course_name": "Computación Cuántica"},
            )
            assert r_issue.status_code == 201
            code = r_issue.json()["certificate_code"]

            r_me = client.get("/certificates/me", headers={"Authorization": "Bearer fake-token"})
            assert r_me.status_code == 200
            assert len(r_me.json()) == 1
            assert r_me.json()[0]["certificate_code"] == code

        r_verify = client.get(f"/certificates/{code}")
        assert r_verify.status_code == 200
        assert r_verify.json()["course_name"] == "Computación Cuántica"
