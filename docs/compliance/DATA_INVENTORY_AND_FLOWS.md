# Inventario de Datos Personales y Mapa de Flujos (`DATA_INVENTORY_AND_FLOWS.md`)

> **Documento:** `docs/compliance/DATA_INVENTORY_AND_FLOWS.md`  
> **Fuentes verificadas:** `db/models/unified_schema.py`, `kroniam/`, `backend/kronlearn-shared/kronlearn_shared/`, `frontend/kronlearn-app/src/`.

---

## 1. Inventario y Clasificación de Datos Personales

| Categoría | Datos / Campos Exactos | Ubicación (Servicio / Tabla) | Clasificación | Base de Licitud Sugerida |
| --- | --- | --- | --- | --- |
| **Identidad y Autenticación** | `sub` (UUID inmutable), `issuer`, `organization_id`, `legacy_user_ref`, roles por organización; credenciales gestionadas externamente por KronIAM | **KronIAM** (`blandskron/kroniam:1.1.0`) + `kronlearn_db`: `user_identities` (`0021`) | **PII Directa / Credencial (en KronIAM) + Vínculo `(iss, sub)`** | Ejecución de contrato / servicio solicitado (GDPR Art. 6.1.b) |
| **Perfil Educativo y Demográfico** | `user_ref`, `full_name` y `country` (cifrados), `age_band` (la edad exacta solo se usa para verificar `MIN_AGE` y no se guarda), `target_topic`, `prior_knowledge_level`, `pace`, `language`, `status`, `profile_payload`, respuestas del diagnóstico | `kronlearn-learner-profile-service` (`kronlearn_db`: `learner_profiles`, `diagnostic_scenarios`) | **PII / Perfilamiento educativo**. Menores de `MIN_AGE` (14) no pueden crear perfil | Consentimiento `educational_profiling` (obligatorio para personalizar) |
| **Progreso y Desempeño Académico** | `overall_score`, `objective_met`, `signal_payload`, `score`, `passed`, `feedback`, `progress_ratio`, `artifacts`, `notes` | `evaluation-service`, `learning-paths-service`, `activities-service` (`evaluations`, `user_level_progress`, `level_attempts`, `user_activity_progress`, `catalog_enrollments`, `certificate_reviews`; esta última guarda el nombre del estudiante para el diploma y el comentario del instructor) | **PII Académica / Perfilamiento** | Ejecución de contrato + Transparencia IA |
| **Acompañamiento y Estado Emocional** | `display_name`, `emotional_state`, `key_points`, `coaching_conversation_turns.content`, `emotion`, `coaching_interactions.message` | `kronlearn-coaching-service` (`coaching_user_context`, `coaching_conversation_turns`, `coaching_interactions`) | **PII Sensible / Afectiva (alto riesgo)** | Consentimiento explícito, granular y revocable (GDPR Art. 6.1.a / 9) |
| **Certificación Pública** | `student_name`, `course_name`, `certificate_code`, `pdf_url`, `issued_at` | `kronlearn-certificates-service` (`certificates`, `user_course_completions`) | **PII Verificable** | Ejecución de contrato / Interés legítimo verificable |
| **Interacción Social y Gamificación** | `challenger_ref`, `challenged_ref`, `message`, `author_name`, `debate_answers.content`, `total_points`, ledger de XP (`points_transactions`: origen, emisor, `actor_ref` de administradores), `user_streaks` (incluye zona horaria), `user_study_days`, `user_badges`, `hidden_from_leaderboard`, `points_award_rejections` | `challenges-service`, `evaluation-service`, `gamification-service` | **PII Seudonimizada / Perfilamiento de hábitos** (los días de estudio y la zona horaria revelan rutina y ubicación aproximada) | Ejecución de contrato; la exposición pública en el leaderboard es opcional (`show_in_leaderboard`) |
| **Telemetría y Trazabilidad** | `trace_id`, `user_ref`, `model_name`, `latency_ms`, `total_tokens` | `kronlearn_db`: `outbox_events`; métricas y logs JSON stdout (las trazas del gateway LLM quedan en memoria del proceso) | **Metadatos Técnicos + Identificador** | Interés legítimo de seguridad y auditoría (Art. 6.1.f) |
| **Estado en Cliente (Navegador)** | Tokens OIDC de KronIAM (`accessToken` opaco, `idToken`, `refreshToken` rotativo) solo en memoria (`tokenStore`). En `sessionStorage` solo vive el estado efímero PKCE durante la redirección y un marcador booleano sin secretos (`kronlearn.oidc.session_active`) para restaurar sesión con `prompt=none`. En `localStorage` quedan `previous_done`, notas del workspace y el tema; las claves heredadas `kronlearn.auth`, `token` y `kronlearn.user` se purgan al cargar | `frontend/kronlearn-app` (`kroniam.service.ts`, `token.store.ts`, `user.store.ts`) | **Credencial efímera en memoria** | Sin credenciales persistentes en `localStorage` |

---

## 2. Mapa de Flujos de Datos (Internos y Externos)

```mermaid
flowchart LR
    U["Estudiante (Angular 20 SPA/SSR)"] -->|HTTPS + OIDC PKCE S256| IAM["KronIAM (blandskron/kroniam:1.1.0)"]
    U -->|HTTPS + Bearer opaco| API["Microservicios FastAPI (8001-8030)"]
    API -->|Introspección RFC 7662| IAM
    API -->|SQLAlchemy / psycopg| DB[("PostgreSQL kronlearn_db")]
    API -->|Prompts vía LLMGateway| GW{"LLMGateway (kronlearn-shared)"}
    GW -->|Modo Remoto (US/Global)| EXT["Groq API / Google Gemini"]
    GW -->|Modo Local / Privado| LOC["Ollama Local (Contenedor local-ai)"]
    GW -->|Sin red / Contingencia| DET["DeterministicFallbackProvider"]
    API -->|Generación PDF| CERT["certificates-service (PDF local)"]
```

### Puntos Críticos del Flujo de IA
1. **Superficie externa (`Groq` / `Gemini`)**: Cuando `LLM_PROVIDER` apunta a APIs externas, los mensajes enviados desde `profile_service.py`, `coaching_service.py`, `curriculum_service.py` y `ai_evaluator.py` salen de la infraestructura local hacia jurisdicciones fuera de Chile/UE.
2. **Mitigación arquitectónica nativa disponible**: El ecosistema ya soporta `Ollama` local (`profiles: ["local-ai"]` en `deploy/docker-compose.yml`), lo que permite operar **sin transferencias internacionales** cuando se exige soberanía de datos.
3. **Ausencia de RAG / Embeddings actualmente**: En la inspección actual del repositorio no existen bases vectoriales ni pipelines de entrenamiento de modelos propios sobre datos de usuarios (riesgo de reentrenamiento externo depende exclusivamente de los términos del proveedor API elegido).

## 3. Derechos ARCO en gamificación y retención

- **Acceso / portabilidad**: `GET /api/v1/privacy/export` (profile) incluye una sección por servicio: `gamification` (saldo, preferencias, ledger sin `actor_ref`, insignias, racha, días de estudio y rechazos), `curriculum`, `evaluation`, `coaching` (contexto con estado emocional, conversación e interacciones), `activities` (progreso y repasos de flashcards), `learning-paths` (cursos personalizados, progreso por nivel, intentos, cursos completados, inscripciones y revisiones de certificado del catálogo, y los cursos de catálogo que escribió) y `notifications`. Si un servicio no responde, la respuesta lo lista en `unavailable_services` y el DSAR queda `partial`.
- **Supresión**: `DELETE /api/v1/privacy/me` llama en paralelo a los 9 servicios con datos del usuario: gamification, curriculum, evaluation, coaching, activities, learning-paths, notifications, challenges y certificates. En gamification se borran las seis tablas del usuario y su `actor_ref` en ajustes a terceros se reemplaza por `erased`. En learning-paths los cursos de catálogo que escribió un instructor se conservan (otros estudiantes dependen de ellos) y su autor, quien publicó cada versión y quien resolvió cada revisión pasan a `erased`. Los servicios que fallen quedan en un evento `privacy.user_erasure_requested` pendiente que `POST /privacy/internal/erasure/retry` reintenta.
- **Contenido compartido**: no se borran las actividades ni el glosario (son de todos) ni los cursos de catálogo; sí los cursos personalizados del usuario, con lo que cuelga de ellos.
- **Sin tablas huérfanas**: `ai_traces` y `user_course_progress` no tenían servicio dueño y se retiraron en la migración `0016`; toda tabla con `user_ref` pertenece a un servicio que la exporta y la suprime.
- **Consentimientos**: catálogo cerrado (`educational_profiling`, `ai_external_processing`, `affective_coaching`) atado a la versión del aviso. Se piden en el onboarding y se cambian en Privacidad y Preferencias. Sin `ai_external_processing` ningún dato del usuario sale a proveedores externos (profile, curriculum, coaching y evaluation usan solo modelos locales); sin `affective_coaching`, coaching no detecta ni guarda el estado emocional. Los servicios verifican con `ConsentChecker` (caché de 60 s, fallo cerrado).
- **Rectificación**: `PATCH /api/v1/profile/me` corrige tema, objetivos, nivel, ritmo, idioma, nombre y país sin repetir el diagnóstico.
- **Auditoría**: `privacy_audit_logs` registra consentimientos, creación, diagnóstico y rectificación del perfil, exportaciones y supresiones, con el actor seudonimizado.
- **Registro de la solicitud**: `dsar_requests` y `consent_records` conservan el `user_ref` como evidencia de cumplimiento de la propia solicitud.
- **Oposición a la exposición pública**: el estudiante puede ocultarse del leaderboard global y de la liga semanal (Ajustes → Privacidad). En la liga, si gamification no responde, challenges usa la última lista conocida (60 s); sin lista previa, muestra a todos y registra una advertencia.

| Dato | Plazo | Acción (`db/scripts/retention_manager.py`) |
| --- | --- | --- |
| `points_transactions` | 365 días | Consolidación por usuario en un movimiento `consolidated` (el saldo no cambia) |
| `user_study_days` | 365 días | Borrado |
| `points_award_rejections` | 90 días | Borrado |
