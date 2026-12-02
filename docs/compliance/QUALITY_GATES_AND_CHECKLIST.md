# Estrategia de Pruebas, Quality Gates y Checklist de Cumplimiento

> **Documento:** `docs/compliance/QUALITY_GATES_AND_CHECKLIST.md`

---

## 1. Estrategia de Pruebas y Compliance-as-Code

| Tipo de Prueba | Alcance | Evidencia Requerida |
| --- | --- | --- |
| **Migraciones y Schema (`db/tests`)** | Tablas `consent_records`, `dsar_requests`, `privacy_audit_logs` y TTLs | `upgrade head` -> `downgrade -1` -> `upgrade head` sin pérdida de datos. |
| **Redacción PII en IA (`kronlearn-shared`)** | `PIIRedactor` y `LLM_PRIVACY_MODE=strict-local` | Mock HTTP de `Groq`/`Gemini` verifica ausencia de emails, nombres y teléfonos en el payload saliente. |
| **Derechos ARCO / ARCOP** | `GET /me/export` y `DELETE /me` | Fixture sintética multi-servicio confirma exportación JSON íntegra y purga/anonimización en las 30 tablas + `auth_user`. |
| **Sesión y Frontend (`kronlearn-app`)** | `token.store.ts`, `user.store.ts`, UI de consentimiento y aviso IA | Specs unitarias verifican `localStorage` vacío de JWT/PII y bloqueo de registro sin consentimiento. |
| **Gobernanza Automática (CI)** | `.github/workflows/kronlearn-ci.yml` | `npx --yes kronforge validate .` (`0` errores/warnings) + `kronforge score .` (`>= 90`). |

---

## 2. Checklist de Cumplimiento Pre-Producción

### Técnico (Implementado en Ciclos 1–5)
- [x] Tabla `consent_records` (ISO/IEC TS 27560:2023) desplegada en `db/` y endpoints de consentimiento/revocación activos.
- [x] Endpoint de aviso de privacidad versionado (`/api/v1/privacy/notice`) y cliente `PrivacyApiService` en `frontend/kronlearn-app`.
- [x] Endpoints ARCO/ARCOP funcionales (`GET /api/v1/privacy/export`, `DELETE /api/v1/privacy/me`, `GET /auth/me/export/`, `DELETE /auth/me/`).
- [x] `localStorage` libre de tokens JWT y perfiles PII (sesión en memoria + cookies `HttpOnly`).
- [x] `PIIRedactor` activo en `LLMGateway` y modo `LLM_PRIVACY_MODE=strict-local` (`Ollama`) verificado.
- [x] *Age-gate* y flujo de autorización parental operativo para menores de edad (`age < 14`).
- [x] Etiquetado de interacción con IA (`/api/v1/evaluation/ai-transparency`, EU AI Act Art. 50) y apelación humana (`/api/v1/evaluation/appeal`, GDPR Art. 22).
- [x] `FieldEncryptor` (AES/Fernet), `retention_manager.py` y tabla `privacy_audit_logs` implementados.
- [x] `user_ref` seudonimizado con HMAC (`pseudonymize_ref`) en `ai_traces` y logs JSON sin PII.

### Jurídico / Organizacional (Requiere Aprobación Humana Obligatoria)
- [ ] Definición formal de Responsable vs Encargado del tratamiento según despliegue.
- [ ] DPA y SCCs firmados con proveedores LLM externos (o decisión formal de usar solo `Ollama` local).
- [ ] Textos legales definitivos de Política de Privacidad, Consentimiento y Aviso de Menores aprobados por asesoría legal.
- [ ] DPIA / EIPD formal (ISO/IEC 29134) evaluada y firmada antes de habilitar perfilamiento en producción.
- [ ] Canal operativo y protocolo de notificación de brechas (72h GDPR Art. 33 / Agencia Chile Ley 21.719).

---

## 3. Registro de Decisiones Arquitectónicas de Privacidad (ADRs)
- **ADR-PRIV-01**: Adoptar **ISO/IEC TS 27560:2023** como esquema base de `consent_records` para garantizar interoperabilidad y trazabilidad probatoria.
- **ADR-PRIV-02**: Mantener **`Ollama` local como ruta de soberanía de datos (`strict-local`)** y exigir `PIIRedactor` obligatorio antes de cualquier proveedor LLM remoto.
- **ADR-PRIV-03**: Centralizar toda creación y purga de esquema en `db/` (`db_manager.py` y `retention_manager.py`), prohibiendo DDL en los microservicios `backend/`.
