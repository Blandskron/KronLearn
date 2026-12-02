# Registro de Riesgos y Arquitectura Objetivo de Privacidad (`PRIVACY_ARCHITECTURE_AND_RISKS.md`)

> **Documento:** `docs/compliance/PRIVACY_ARCHITECTURE_AND_RISKS.md`  
> **Principios rectores:** Privacy by Design (ISO/IEC 31700-1), Privacy by Default, Security by Design, Defense in Depth, Least Privilege, Data Minimization, Compliance as Code y Accountability.

---

## 1. Registro de Riesgos (DPIA / PIA Inicial)

| ID | Riesgo | Brecha Asociada | Probabilidad | Impacto | Nivel | Mitigación Planificada |
| --- | --- | --- | --- | --- | --- | --- |
| **R-01** | Tratamiento ilícito por falta de consentimiento verificable y aviso de privacidad | GAP-01, GAP-02 | Alta | Muy Alto | **Crítico** | `consent_records` (ISO TS 27560) + aviso versionado obligatorio en UI. |
| **R-02** | Incumplimiento legal de derechos ARCO/ARCOP (plazos legales y portabilidad) | GAP-03 | Alta | Muy Alto | **Crítico** | Orquestador DSAR (`GET /me/export`, `DELETE /me` con cascada/anonimización). |
| **R-03** | Robo de JWT y perfil desde `localStorage` ante XSS | GAP-04 | Media | Alto | **Alto** | Sesión exclusiva vía cookies `HttpOnly; SameSite=Strict; Secure` + CSRF. |
| **R-04** | Exposición de PII en prompts enviados a proveedores LLM externos | GAP-06 | Alta | Alto | **Alto** | `PIIRedactor` en `LLMGateway` + modo `local-only` (`Ollama`) + DPA/SCCs. |
| **R-05** | Perfilamiento de menores sin autorización parental verificable | GAP-05 | Media | Muy Alto | **Alto** | *Age-gate* en registro/perfilamiento y bloqueo sin consentimiento parental. |
| **R-06** | Opacidad en evaluación automatizada por IA (EU AI Act Art. 50 / Anexo III) | GAP-07 | Alta | Alto | **Alto** | Etiquetado explícito de IA en UI + flujo de revisión humana en evaluaciones. |
| **R-07** | Acumulación indefinida de conversaciones emocionales (`coaching`) y trazas | GAP-08 | Alta | Medio | **Alto** | TTLs por categoría + job de purga y seudonimización programada. |
| **R-08** | Lectura en claro de historial emocional/cognitivo si hay acceso a BD/backups | GAP-09 | Media | Alto | **Medio** | Cifrado a nivel de aplicación (AES-GCM / Fernet) en columnas sensibles. |
| **R-09** | Correlación de identidad en `ai_traces` ante fuga de telemetría | GAP-11 | Media | Medio | **Medio** | Hash HMAC con sal rotativa para `user_ref` en `ai_traces` y logs de auditoría. |
| **R-10** | Respuesta tardía (>72h) ante brecha de seguridad/privacidad | GAP-12 | Media | Alto | **Medio** | Protocolo de respuesta a incidentes + runbook de notificación y rotación de claves. |

---

## 2. Arquitectura Objetivo (Privacy by Design & Default)

Sin romper la arquitectura de microservicios existente (`backend/`, `db/`, `frontend/`), se introducen **5 capas transversales no disruptivas**:

1. **Capa de Gobernanza y Consentimiento (`db/` + `auth-service` / `profile-service`)**:
   - Nuevas tablas en `db/models/unified_schema.py` (vía migración Alembic):
     - `consent_records` conforme a **ISO/IEC TS 27560:2023** (`id`, `user_ref`, `purpose`, `policy_version`, `status`, `legal_basis`, `granted_at`, `revoked_at`, `evidence_hash`).
     - `dsar_requests` (`id`, `user_ref`, `request_type` [`export`|`delete`|`rectify`|`restrict`], `status`, `requested_at`, `completed_at`).
     - `privacy_audit_logs` (registro inmutable sin PII en claro).
2. **Orquestador DSAR (ARCO / ARCOP)**:
   - Endpoint unificado en `kronlearn-auth-service` que coordina mediante `OutboxEventRecord` o llamadas internas con `APIKeyValidator` la exportación (`JSON` estructurado) y la eliminación/seudonimización en los 11 servicios de `kronlearn_db` y en `user_kronlearn_db`.
   - Excepción controlada: `certificates` conserva registro mínimo antifraude o lo anonimiza según solicitud y obligación legal aplicable.
3. **Middleware de Privacidad en `LLMGateway` (`kronlearn-shared`)**:
   - `PIIRedactor`: antes de invocar proveedores externos (`Groq`, `Gemini`), enmascara correos, teléfonos, documentos de identidad y nombres propios (`[REDACTED_EMAIL]`, `[USER_TOKEN]`).
   - Política `LLM_PRIVACY_MODE`: `strict-local` (solo `Ollama` local + `deterministic`) vs `redacted-external` (permite `Groq`/`Gemini` solo tras pasar `PIIRedactor`).
4. **Sesión Segura sin PII en `localStorage` (`frontend/kronlearn-app`)**:
   - Eliminar almacenamiento de JWT y perfil en `localStorage`; usar cookies `HttpOnly` ya soportadas por `auth-service` + cabecera CSRF y estado volátil en memoria (`Angular signals`).
   - Añadir banner/modal de privacidad, *age-gate*, aviso EU AI Act Art. 50 ("Generado por IA") y vista "Mis Datos y Privacidad" (descargar/eliminar cuenta/revocar consentimientos).
5. **Cifrado Selectivo y Retención Automatizada**:
   - `FieldEncryptor` en `kronlearn-shared` (AES-GCM / Fernet con clave en variable de entorno `PII_ENCRYPTION_KEY`) para `coaching_conversation_turns.content` y `learner_profiles.profile_payload`.
   - Job CLI `db/scripts/retention_manager.py` ejecutado por cron/worker para purgar conversaciones y trazas vencidas.
