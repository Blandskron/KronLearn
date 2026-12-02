# Seguridad del Servicio (`SECURITY.md`)

- **Autenticación**: `POST /certificates/`, `GET /certificates/me` y `POST /certificates/{code}/revoke` exigen JWT RS256 válido (`JWT_PUBLIC_KEY` / `KEYS_DIR/public.pem`).
- **Prevención XSS / SSTI**: Jinja2 con `select_autoescape(["html", "xml"])`, sin recursos remotos ni HTML generado por IA.
- **Anti-enumeración**: códigos con entropía de 48 bits (`secrets.token_hex(6)`) + rate limiting en rutas públicas.
- **Gestión de secretos**: `CERT_SIGNING_SECRET` se lee exclusivamente por variable de entorno; nunca se almacenan claves privadas en el repositorio ni en los PDFs.
- **Idempotencia e Inmutabilidad**: `idempotency_key` único en `certificate_credentials` y snapshot JSON inmutable protegido por SHA-256.
