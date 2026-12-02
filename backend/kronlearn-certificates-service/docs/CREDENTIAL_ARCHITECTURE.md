# Arquitectura de Credenciales (`CREDENTIAL_ARCHITECTURE.md`)

## Modelo de Datos
- `certificates` (`Certificate`): tabla canónica compatible con `db/models/unified_schema.py` y certificados históricos.
- `certificate_credentials` (`CertificateCredential`): snapshot inmutable JSON, `idempotency_key`, `certificate_type`, `discipline`, `difficulty_level`, `language`, `rubric_id`, `evaluation_score`, `template_version`, `status` (`valid`, `revoked`, `expired`), `integrity_sha256`, `pdf_sha256` y `signature_hmac`.
- `certificate_audit_events` (`CertificateAuditEvent`): trazabilidad de eventos (`issued`, `downloaded`, `revoked`).

## Estándares Internacionales
- **W3C Verifiable Credentials 2.0 / 1EdTech Open Badges 3.0**: exportado en `GET /certificates/{code}/credential` con contexto JSON-LD oficial.
- **Diferenciación explícita**:
  - *Verificación en servidor*: `GET /certificates/{code}`.
  - *Integridad SHA-256*: `GET /certificates/{code}/integrity` sobre el snapshot canónico inmutable y el PDF generado.
  - *Firma HMAC-SHA256*: verificada únicamente cuando `CERT_SIGNING_SECRET` está configurado en entorno.
  - *PAdES / Ed25519*: documentado en `ROADMAP.md` para firma electrónica cualificada de PDF.
