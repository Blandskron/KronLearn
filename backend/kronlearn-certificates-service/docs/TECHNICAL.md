# Documentación Técnica — `kronlearn-certificates-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/`, `/health`, `/ready` | Pública | Observabilidad |
| `POST` | `/certificates/` | JWT | Emite credencial idempotente con reglas deterministas |
| `GET` | `/certificates/me` | JWT | Lista certificados del usuario |
| `POST` | `/certificates/{code}/revoke` | JWT | Revoca un certificado con trazabilidad |
| `GET` | `/certificates/{code}` | Pública (rate-limited) | Verifica validez/revocación |
| `GET` | `/certificates/{code}/html` | Pública (rate-limited) | Renderiza HTML (`?lang=es\|en&theme=light\|dark`) |
| `GET` | `/certificates/{code}/download` | Pública (rate-limited) | Descarga PDF A4 horizontal + `X-Credential-SHA256` |
| `GET` | `/certificates/{code}/integrity` | Pública (rate-limited) | Verifica digest SHA-256 y firma HMAC |
| `GET` | `/certificates/{code}/credential` | Pública (rate-limited) | Payload W3C VC 2.0 / Open Badges 3.0 |

## Modelos de Datos (`app/models/certificate.py`)
- `Certificate` (`certificates`): compatible con `db/models/unified_schema.py`.
- `CertificateCredential` (`certificate_credentials`): metadatos académicos, idempotencia, estado, SHA-256 y snapshot inmutable.
- `CertificateAuditEvent` (`certificate_audit_events`): auditoría de emisión, descarga y revocación.
