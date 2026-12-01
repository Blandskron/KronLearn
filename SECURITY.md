# Política de Seguridad (`SECURITY.md`)

## Controles de Seguridad Implementados
- **JWT Asimétrico RS256**: Solo `kronlearn-auth-service` posee la clave privada de firma.
- **API Keys Inter-Servicio**: Validación en tiempo constante (`hmac.compare_digest`) mediante `kronlearn_shared.security.APIKeyValidator`.
- **Aislamiento de Credenciales**: Prohibido almacenar secretos en el código o en el bundle de `frontend/kronlearn-app`.
- **Protección CORS y Cookies**: Cookies `HttpOnly`, `SameSite=Strict`, `Secure` configurable por entorno y orígenes CORS explícitos.

## Reporte de Vulnerabilidades
Si descubres una vulnerabilidad de seguridad, **no abras un issue público**. Envía un reporte detallado a:
- **Correo de seguridad**: `security@blandskron.com`

Incluye pasos de reproducción, impacto estimado y componente afectado (`backend/*` o `frontend/`). Responderemos en un plazo máximo de 72 horas.
