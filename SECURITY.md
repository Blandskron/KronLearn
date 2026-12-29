# Política de Seguridad (`SECURITY.md`)

## Controles de Seguridad Implementados
- **Identidad y Autenticación vía KronIAM (`blandskron/kroniam:1.1.0`)**:
  - Frontend SPA con OpenID Connect Authorization Code + **PKCE `S256`**, `state`, `nonce` y verificación de `iss` (RFC 9207).
  - Microservicios FastAPI con **introspección RFC 7662** de tokens opacos contra KronIAM (caché en memoria ≤ 60 s y acotado a `exp`), comprobación de audiencia (`resource`), rechazo de `subject_type` de servicio/agente en rutas de usuario y roles acotados estrictamente a `organization` (`KRONIAM_ALLOWED_ORGANIZATIONS` / `KRONIAM_ADMIN_SUBS`).
- **Identidad Inter-Servicio (Cuentas de Servicio KronIAM + API Keys)**:
  - Cuentas de servicio/agente en KronIAM `1.1.0` (`svc-<servicio>`, `client_credentials` + `resource`, `subject_type` `service`/`agent` y roles de mínimo privilegio `service.<nombre>`) validadas con `verify_internal_caller` y exclusión mutua estricta (los tokens de máquina responden `401` en rutas humanas y los tokens humanos responden `401` en rutas internas).
  - Respaldo compatible mediante `INTERNAL_API_KEYS` en tiempo constante (`hmac.compare_digest`, `kronlearn_shared.security.APIKeyValidator`).
- **Aislamiento de Credenciales**: Prohibido almacenar secretos, claves de cliente o tokens en el código, en `localStorage` o en el bundle de `frontend/kronlearn-app` (`kroniam/app.env` excluido de Git).
- **Protección CORS y Cabeceras**: Orígenes CORS explícitos (`build_cors_config`) y CSP estricta en Nginx.

## Reporte de Vulnerabilidades
Si descubres una vulnerabilidad de seguridad, **no abras un issue público**. Envía un reporte detallado a:
- **Correo de seguridad**: `security@blandskron.com`

Incluye pasos de reproducción, impacto estimado y componente afectado (`backend/*`, `frontend/` o `kroniam/`). Responderemos en un plazo máximo de 72 horas.
