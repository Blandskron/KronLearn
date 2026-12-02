# FRONTEND_SECURITY — Auditoría de Seguridad Frontend (OWASP & Angular)

> **Alcance:** Evaluación basada en OWASP ASVS/Top 10 y `angular.dev/best-practices/security` sobre los 255 archivos propios del frontend y `package-lock.json`.

---

## 1. Hallazgos de Seguridad Verificados

| ID | Severidad | Hallazgo | Evidencia Exacta | Mitigación Planificada |
|---|---|---|---|---|
| **SEC-01** | `P0` | **55 vulnerabilidades en dependencias npm** (`5 critical`, `37 high`, `12 moderate`, `1 low`) | `npm audit`: `@angular/ssr` (critical), `cross-spawn`, `piscina`, `proxy-addr`, `tar`, `@angular/{core,common,compiler,forms,router,build,cli}` | Actualizar familia Angular a `20.3.35+` / `21.x` y regenerar `package-lock.json` en Ciclo 1; activar `npm audit --audit-level=high` en CI. |
| **SEC-02** | `P0` | `bypassSecurityTrustResourceUrl` sin validación de MIME del blob | `src/app/features/certificates/preview/preview.page.ts:67` | Validar `blob.type === 'application/pdf'` antes de `URL.createObjectURL(blob)`, revocar siempre en `DestroyRef.onDestroy` y documentar revisión de seguridad. |
| **SEC-03** | `P1` | Tokens JWT almacenados en `localStorage` (expuestos si ocurre XSS) | `src/app/core/auth/token.store.ts` y 20 archivos con acceso directo a `localStorage` | Corto plazo (Ciclo 1): centralizar en `SafeStorageService` + endurecer CSP/XSS. Mediano plazo (con backend): migrar a cookies `HttpOnly; Secure; SameSite=Lax` + CSRF token. |
| **SEC-04** | `P1` | CSP en `nginx.conf` permite `style-src 'self' 'unsafe-inline'` | `frontend/kronlearn-app/nginx.conf:14` | Evaluar nonces/hashes en SSR o estilos compilados; añadir `object-src 'none'`, `base-uri 'self'`, `frame-ancestors 'none'`, `form-action 'self'` y `HSTS` en producción TLS. |
| **SEC-05** | `P1` | Falta validación en runtime de respuestas de API e IA | `*.api.ts` confía en casting TypeScript (`this.http.get<T>`) sin type guards | Añadir validadores/type guards en frontera HTTP, especialmente para payloads generados por IA (`curriculum`, `evaluation`, `coaching`, `profile`). |
| **SEC-06** | `P2` | `console.log`/`warn`/`error` en 22 archivos | Ej. `dashboard.page.ts`, `auth.service.ts`, `error.interceptor.ts` | Reemplazar por `LoggerService` que filtre PII y silencie trazas debug en producción. |
| **SEC-07** | `P2` | Verificación de `Open Redirect` en `returnUrl` post-login | `auth.guard.ts` / `login.page.ts` | Validar que todo `returnUrl` sea ruta interna relativa (`startsWith('/') && !startsWith('//')`). |

---

## 2. Controles Positivos Ya Verificados (Conservar)

- **Cero secretos o API keys en cliente:** `environment*.ts` no contiene `apiKeys` ni credenciales internas (cumple `AGENTS.md` Regla 4).
- **Renderizado seguro de lecciones:** `lesson-renderer.component.ts` parsea Markdown a bloques tipados sin `innerHTML` ni `bypassSecurityTrustHtml`.
- **Autorización defensiva:** `AuthGuard` y `AdminGuard` controlan UX, mientras la autorización real se valida en los microservicios backend con RS256.
- **Cabeceras base en Nginx:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` ya configuradas.

---

## 3. Reglas Permanentes de Seguridad

1. **Cero `bypassSecurityTrust*` nuevos** sin revisión explícita de seguridad y justificación en ADR.
2. **SVG seguros:** Prohibido `<script>`, `<foreignObject>`, handlers `on*` y recursos externos en `public/assets/`.
3. **Trusted Types:** Evaluar activación progresiva de `require-trusted-types-for 'script'` compatible con Angular 21+ en Ciclo 8.
4. **Contenido IA no confiable:** Todo texto/código/fórmula generado por IA se renderiza mediante nodos tipados de Angular (escape automático), nunca como HTML crudo.
