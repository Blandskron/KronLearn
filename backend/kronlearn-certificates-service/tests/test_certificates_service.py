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
            assert r2.status_code == 200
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


def test_student_ownership_idempotency_200_and_strict_score_rules(monkeypatch):
    with _setup_test_client(monkeypatch) as client:
        # Admin emite certificado para el estudiante "student-42"
        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "admin-1", "groups": ["admin"]}):
            # achievement sin evaluation_score -> 422
            r_no_score = client.post(
                "/certificates/",
                headers={"Authorization": "Bearer fake-token"},
                json={
                    "user_ref": "student-42",
                    "student_name": "Grace Hopper",
                    "course_name": "Compiladores",
                    "certificate_type": "achievement",
                },
            )
            assert r_no_score.status_code == 422

            payload = {
                "user_ref": "student-42",
                "student_name": "Grace Hopper",
                "course_name": "Compiladores",
                "discipline": "Ciencias de la Computación",
                "certificate_type": "mastery",
                "evaluation_score": 94.0,
                "idempotency_key": "idem-student-42-compiladores",
            }
            r1 = client.post("/certificates/", headers={"Authorization": "Bearer fake-token"}, json=payload)
            assert r1.status_code == 201
            assert r1.json()["user_ref"] == "student-42"
            assert r1.json()["pdf_url"].endswith("/download")

            # Replay idempotente retorna 200 con mismo código
            r2 = client.post("/certificates/", headers={"Authorization": "Bearer fake-token"}, json=payload)
            assert r2.status_code == 200
            assert r2.json()["certificate_code"] == r1.json()["certificate_code"]

        # El estudiante "student-42" ve su certificado enriquecido en GET /certificates/me
        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "student-42", "groups": ["user"]}):
            r_me = client.get("/certificates/me", headers={"Authorization": "Bearer fake-token"})
            assert r_me.status_code == 200
            items = r_me.json()
            assert len(items) == 1
            assert items[0]["certificate_code"] == r1.json()["certificate_code"]
            assert items[0]["status"] == "valid"
            assert items[0]["valid"] is True
            assert items[0]["certificate_type"] == "mastery"
            assert items[0]["discipline"] == "Ciencias de la Computación"


def test_cycle2_html_inline_css_409_re_revoke_retry_after_and_gdpr_erasure(monkeypatch):
    from app.core.config import get_settings

    with _setup_test_client(monkeypatch) as client:
        monkeypatch.setenv("INTERNAL_API_KEYS", "internal-erasure-key")
        get_settings.cache_clear()
        assert client.get("/ready").status_code == 200

        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "admin-1", "groups": ["admin"]}):
            r_issue = client.post(
                "/certificates/",
                headers={"Authorization": "Bearer fake-token"},
                json={
                    "user_ref": "student-gdpr-7",
                    "student_name": "Marie Curie",
                    "course_name": "Física Nuclear",
                },
            )
            assert r_issue.status_code == 201
            code = r_issue.json()["certificate_code"]

        # HTML autocontenido con CSS inline y cabeceras CSP/nosniff
        r_html = client.get(f"/certificates/{code}/html")
        assert r_html.status_code == 200
        assert "<style>" in r_html.text
        assert 'href="styles/base.css"' not in r_html.text
        assert r_html.headers.get("x-content-type-options") == "nosniff"
        assert "default-src 'none'" in r_html.headers.get("content-security-policy", "")

        # Re-revocación retorna 409 Conflict
        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "admin-1", "groups": ["admin"]}):
            r_rev1 = client.post(
                f"/certificates/{code}/revoke",
                headers={"Authorization": "Bearer fake-token"},
                json={"reason": "Revocación administrativa inicial"},
            )
            assert r_rev1.status_code == 200
            r_rev2 = client.post(
                f"/certificates/{code}/revoke",
                headers={"Authorization": "Bearer fake-token"},
                json={"reason": "Intento de re-revocación duplicada"},
            )
            assert r_rev2.status_code == 409

        # GDPR Art. 17 erasure requiere X-API-KEY válida y anonimiza PII
        assert client.post("/certificates/internal/erasure/student-gdpr-7").status_code == 401
        r_erase = client.post(
            "/certificates/internal/erasure/student-gdpr-7",
            headers={"X-API-KEY": "internal-erasure-key"},
        )
        assert r_erase.status_code == 200
        assert r_erase.json()["certificates_redacted"] == 1

        r_after = client.get(f"/certificates/{code}")
        assert r_after.status_code == 200
        assert r_after.json()["student_name"] == "Titular anonimizado"
        assert r_after.json()["status"] == "redacted"
        assert r_after.json()["valid"] is False


def test_cycle4_api_v1_prefix_jwks_and_ed25519_w3c_vc_proof(monkeypatch):
    import base64
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

    priv = Ed25519PrivateKey.generate()
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")

    with _setup_test_client(monkeypatch) as client:
        monkeypatch.setenv("CERT_SIGNING_PRIVATE_KEY", priv_pem)

        r_jwks = client.get("/.well-known/jwks.json")
        assert r_jwks.status_code == 200
        keys = r_jwks.json()["keys"]
        assert len(keys) == 1
        assert keys[0]["crv"] == "Ed25519"
        assert keys[0]["alg"] == "EdDSA"

        with patch("app.api.deps.verify_jwt_and_get_payload", return_value={"sub": "admin-1", "groups": ["admin"]}):
            r_issue = client.post(
                "/api/v1/certificates/",
                headers={"Authorization": "Bearer fake-token"},
                json={
                    "user_ref": "student-vc-9",
                    "student_name": "Emmy Noether",
                    "course_name": "Álgebra Abstracta",
                },
            )
            assert r_issue.status_code == 201
            code = r_issue.json()["certificate_code"]

        r_vc = client.get(f"/api/v1/certificates/{code}/credential")
        assert r_vc.status_code == 200
        vc = r_vc.json()
        assert "proof" in vc
        assert vc["proof"]["cryptosuite"] == "eddsa-rdfc-2022"

        # Verificación criptográfica externa usando la clave pública de /.well-known/jwks.json
        x_b64 = keys[0]["x"] + "=" * (-len(keys[0]["x"]) % 4)
        pub = Ed25519PublicKey.from_public_bytes(base64.urlsafe_b64decode(x_b64))
        sig_b64 = vc["proof"]["proofValue"] + "=" * (-len(vc["proof"]["proofValue"]) % 4)
        pub.verify(base64.urlsafe_b64decode(sig_b64), vc["integrity"]["digest"].encode("utf-8"))
