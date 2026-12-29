# Documentación Técnica — `certificates`

## Endpoints

Prefijo canónico `/api/v1/certificates/*` (con alias retrocompatible `/certificates/*`):

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/`, `/health`, `/ready` | Pública | Observabilidad y readiness de PostgreSQL |
| `GET` | `/.well-known/jwks.json` | Pública | Clave pública Ed25519 del emisor (RFC 8037) |
| `POST` | `/api/v1/certificates/` | KronIAM Bearer (`admin`/`issuer` o `service.*`) o `X-API-KEY` | Emite credencial idempotente (`201` creada / `200` replay) con `user_ref` destino y reglas deterministas (`achievement >= 70`, `mastery >= 85`) |
| `GET` | `/api/v1/certificates/me` | KronIAM Bearer | Lista paginada (`limit`/`offset`) de `CertificatePublic` del estudiante autenticado |
| `POST` | `/api/v1/certificates/{code}/revoke` | KronIAM Bearer (`admin`/`issuer`) | Revoca un certificado con trazabilidad pseudonimizada (`409` si ya fue revocado) |
| `POST` | `/api/v1/certificates/internal/erasure/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Anonimiza PII del titular (`status=redacted`, GDPR Art. 17) |
| `GET` | `/api/v1/certificates/{code}` | Pública (rate-limited) | Verifica validez, revocación, expiración o anonimización |
| `GET` | `/api/v1/certificates/{code}/html` | Pública (rate-limited) | Renderiza HTML autocontenido con CSS inline y CSP (`?lang=es\|en&theme=light\|dark`) |
| `GET` | `/api/v1/certificates/{code}/download` | Pública (rate-limited) | Descarga PDF A4 horizontal en memoria sin mutar DB + `X-Credential-SHA256` |
| `GET` | `/api/v1/certificates/{code}/integrity` | Pública (rate-limited) | Verifica digest SHA-256 del snapshot y firma HMAC |
| `GET` | `/api/v1/certificates/{code}/credential` | Pública (rate-limited) | Payload W3C VC 2.0 / Open Badges 3.0 con `proof` Ed25519 opcional |

## Tipografías (`app/fonts/`)
Plus Jakarta Sans (identidad y títulos), Source Serif 4 (títulos académicos y nombre del estudiante), Inter (metadatos) y JetBrains Mono (identificadores y huellas SHA-256), todas OFL-1.1. Los `.ttf`/`.woff2` pueden copiarse o montarse en `app/fonts/` sin depender de CDN; si no están, las hojas de estilo caen en `DejaVu Sans`, `DejaVu Serif` y `DejaVu Sans Mono`.

## Modelos de Datos (`app/models/certificate.py` y `db/models/unified_schema.py`)
- `Certificate` (`certificates`)
- `CertificateCredential` (`certificate_credentials`): metadatos académicos, idempotencia, estado (`valid`, `revoked`, `expired`, `redacted`), SHA-256 y snapshot inmutable (migración `0008_cert_credentials_audit`).
- `CertificateAuditEvent` (`certificate_audit_events`): auditoría con `actor_ref` pseudonimizado (migración `0008_cert_credentials_audit`).
