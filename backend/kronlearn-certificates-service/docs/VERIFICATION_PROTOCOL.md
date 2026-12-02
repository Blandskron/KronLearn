# Protocolo de Verificación (`VERIFICATION_PROTOCOL.md`)

1. Cada credencial recibe un código criptográficamente impredecible (`CERT-YYYY-<12HEX>` via `secrets.token_hex(6)`).
2. El código QR embebido apunta a `APP_BASE_URL/verify?code=<CODE>` sin incrustar datos personales sensibles.
3. Endpoints públicos protegidos por `PublicVerifyRateLimiter` (60 req/min por IP, `HTTP 429` ante enumeración masiva):
   - `GET /certificates/{code}` -> `valid`, `status` (`valid` | `revoked` | `expired`), `student_name`, `course_name`, `issuer_name`, `integrity_sha256`.
   - `GET /certificates/{code}/integrity` -> verificación de digest SHA-256 y firma HMAC.
   - `GET /certificates/{code}/credential` -> JSON-LD W3C VC 2.0 / Open Badges 3.0.
4. **Privacidad**: nunca se exponen RUT, correos, `user_ref` internos ni respuestas de evaluaciones en la verificación pública.
