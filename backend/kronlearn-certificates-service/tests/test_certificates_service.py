"""Tests unitarios, de integración y E2E para kronlearn-certificates-service."""

from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _setup_test_client(monkeypatch):
    monkeypatch.setenv("APP_BASE_URL", "https://kronlearn.example.org")
    monkeypatch.setenv("CERT_SIGNING_SECRET", "test-only-hmac-secret-do-not-use-in-prod")
    from app.core.config import get_settings

    get_settings.cache_clear()

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    import app.core.database as db_mod
    from app.models.certificate import Certificate, CertificateAuditEvent, CertificateCredential  # noqa: F401

    db_mod.engine = engine
    db_mod.SessionLocal = TestingSessionLocal
    db_mod.Base.metadata.create_all(bind=engine)

    from app.main import app
    return TestClient(app)


def test_certificates_health_issue_verify_and_me(monkeypatch):
    with _setup_test_client(monkeypatch) as client:
        assert client.get("/health").status_code == 200

        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "user-77", "groups": ["admin"]}):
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
        assert r_verify.json()["valid"] is True
        assert r_verify.json()["status"] == "valid"


def test_idempotency_deterministic_rules_and_xss_safety(monkeypatch):
    with _setup_test_client(monkeypatch) as client:
        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "user-88", "groups": ["admin"]}):
            # Regla determinista: achievement con score < 70 debe fallar (422)
            r_fail = client.post(
                "/certificates/",
                headers={"Authorization": "Bearer fake-token"},
                json={
                    "student_name": "Alan Turing",
                    "course_name": "Criptografía Aplicada",
                    "certificate_type": "achievement",
                    "evaluation_score": 55,
                },
            )
            assert r_fail.status_code == 422

            # Emisión idempotente con rúbrica y payload potencialmente XSS
            payload = {
                "student_name": "Łukasz Żółć <script>alert(1)</script>",
                "course_name": "Ingeniería de Inteligencia Artificial y Sistemas Distribuidos Avanzados",
                "discipline": "Inteligencia Artificial",
                "difficulty_level": "Avanzado",
                "language": "es",
                "rubric_id": "rubric-ai-01",
                "rubric_version": "1.2.0",
                "evaluation_score": 92.5,
                "duration_hours": 24,
                "competencies": ["Diseño de pipelines RAG", "Evaluación ética de modelos"],
                "idempotency_key": "idem-user88-ai-01",
            }
            r1 = client.post("/certificates/", headers={"Authorization": "Bearer fake-token"}, json=payload)
            r2 = client.post("/certificates/", headers={"Authorization": "Bearer fake-token"}, json=payload)
            assert r1.status_code == 201
            assert r2.status_code == 201
            assert r1.json()["certificate_code"] == r2.json()["certificate_code"]
            assert r1.json()["certificate_type"] == "achievement"
            code = r1.json()["certificate_code"]

        # HTML multilingüe (ES / EN), Dark Premium y XSS escapado
        r_html_es = client.get(f"/certificates/{code}/html?lang=es&theme=light")
        assert r_html_es.status_code == 200
        assert "<script>alert(1)</script>" not in r_html_es.text
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in r_html_es.text
        assert "<svg" in r_html_es.text  # QR y sello SVG embebidos
        assert "Instructor Principal" not in r_html_es.text

        r_html_en = client.get(f"/certificates/{code}/html?lang=en&theme=dark")
        assert r_html_en.status_code == 200
        assert "Certificate of Achievement" in r_html_en.text
        assert "theme-dark" in r_html_en.text


def test_pdf_download_integrity_w3c_vc_and_revocation(monkeypatch):
    with _setup_test_client(monkeypatch) as client:
        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "user-99", "groups": ["admin"]}):
            r_issue = client.post(
                "/certificates/",
                headers={"Authorization": "Bearer fake-token"},
                json={
                    "student_name": "Marie Curie",
                    "course_name": "Física Cuántica y Termodinámica",
                    "discipline": "Física",
                    "language": "en",
                    "certificate_type": "mastery",
                    "evaluation_score": 96.0,
                },
            )
            assert r_issue.status_code == 201
            code = r_issue.json()["certificate_code"]

        # Descarga PDF con header SHA-256
        r_pdf = client.get(f"/certificates/{code}/download")
        assert r_pdf.status_code == 200
        assert r_pdf.headers["content-type"] == "application/pdf"
        assert r_pdf.content.startswith(b"%PDF-")
        assert "x-credential-sha256" in r_pdf.headers

        # Integridad y credencial W3C VC 2.0 / Open Badges 3.0
        r_int = client.get(f"/certificates/{code}/integrity")
        assert r_int.status_code == 200
        assert r_int.json()["snapshot_verified"] is True
        assert r_int.json()["signature_verified"] is True

        r_vc = client.get(f"/certificates/{code}/credential")
        assert r_vc.status_code == 200
        vc = r_vc.json()
        assert "https://www.w3.org/ns/credentials/v2" in vc["@context"]
        assert "OpenBadgeCredential" in vc["type"]

        # Revocación denegada a usuario sin rol admin (403)
        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "student-attacker"}):
            r_forbid_issue = client.post(
                "/certificates/",
                headers={"Authorization": "Bearer fake-token"},
                json={"student_name": "Attacker", "course_name": "Fake"},
            )
            assert r_forbid_issue.status_code == 403
            r_forbid_rev = client.post(
                f"/certificates/{code}/revoke",
                headers={"Authorization": "Bearer fake-token"},
                json={"reason": "Intento de revocación no autorizado"},
            )
            assert r_forbid_rev.status_code == 403

        # Revocación y verificación posterior
        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "admin-1", "groups": ["admin"]}):
            r_rev = client.post(
                f"/certificates/{code}/revoke",
                headers={"Authorization": "Bearer fake-token"},
                json={"reason": "Solicitud administrativa de anulación por duplicado histórico"},
            )
            assert r_rev.status_code == 200
            assert r_rev.json()["status"] == "revoked"
            assert r_rev.json()["valid"] is False

        r_verify_after = client.get(f"/certificates/{code}")
        assert r_verify_after.status_code == 200
        assert r_verify_after.json()["status"] == "revoked"
        assert r_verify_after.json()["valid"] is False


def test_public_verify_rate_limiter():
    from fastapi import HTTPException
    from app.verification.rate_limiter import PublicVerifyRateLimiter

    limiter = PublicVerifyRateLimiter(max_requests=2, window_seconds=60)
    limiter.check("127.0.0.1")
    limiter.check("127.0.0.1")
    try:
        limiter.check("127.0.0.1")
        raise AssertionError("Se esperaba HTTPException 429")
    except HTTPException as exc:
        assert exc.status_code == 429
