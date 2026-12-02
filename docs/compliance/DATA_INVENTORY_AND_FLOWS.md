# Inventario de Datos Personales y Mapa de Flujos (`DATA_INVENTORY_AND_FLOWS.md`)

> **Documento:** `docs/compliance/DATA_INVENTORY_AND_FLOWS.md`  
> **Fuentes verificadas:** `db/models/unified_schema.py`, `backend/kronlearn-auth-service/`, `backend/kronlearn-shared/kronlearn_shared/ai/`, `frontend/kronlearn-app/src/`.

---

## 1. Inventario y Clasificación de Datos Personales

| Categoría | Datos / Campos Exactos | Ubicación (Servicio / Tabla) | Clasificación | Base de Licitud Sugerida |
| --- | --- | --- | --- | --- |
| **Identidad y Autenticación** | `username`, `email`, `password` (hash), grupos/roles | `kronlearn-auth-service` (`user_kronlearn_db`: `auth_user`) | **PII Directa / Credencial** | Ejecución de contrato / servicio solicitado (GDPR Art. 6.1.b) |
| **Perfil Educativo y Demográfico** | `user_ref`, `full_name`, `country`, `age`, `age_band`, `target_topic`, `prior_knowledge_level`, `pace`, `language`, `profile_payload` | `kronlearn-learner-profile-service` (`kronlearn_db`: `learner_profiles`, `diagnostic_scenarios`) | **PII + Datos de Menores (si `age < umbral`)** | Contrato + Consentimiento explícito / Autorización parental (Art. 8 / Ley 21.719) |
| **Progreso y Desempeño Académico** | `overall_score`, `objective_met`, `signal_payload`, `score`, `passed`, `feedback`, `progress_ratio`, `artifacts`, `notes` | `evaluation-service`, `learning-paths-service`, `activities-service` (`evaluations`, `user_level_progress`, `user_activity_progress`, `user_course_progress`) | **PII Académica / Perfilamiento** | Ejecución de contrato + Transparencia IA |
| **Acompañamiento y Estado Emocional** | `display_name`, `emotional_state`, `key_points`, `coaching_conversation_turns.content`, `emotion`, `coaching_interactions.message` | `kronlearn-coaching-service` (`coaching_user_context`, `coaching_conversation_turns`, `coaching_interactions`) | **PII Sensible / Afectiva (alto riesgo)** | Consentimiento explícito, granular y revocable (GDPR Art. 6.1.a / 9) |
| **Certificación Pública** | `student_name`, `course_name`, `certificate_code`, `pdf_url`, `issued_at` | `kronlearn-certificates-service` (`certificates`, `user_course_completions`) | **PII Verificable** | Ejecución de contrato / Interés legítimo verificable |
| **Interacción Social y Gamificación** | `challenger_ref`, `challenged_ref`, `message`, `author_name`, `debate_answers.content`, `total_points` | `challenges-service`, `evaluation-service`, `gamification-service` | **PII Seudonimizada / Contenido de usuario** | Ejecución de contrato |
| **Telemetría y Trazabilidad** | `trace_id`, `user_ref`, `model_name`, `latency_ms`, `total_tokens` | `kronlearn_db`: `ai_traces`, `outbox_events`, logs JSON stdout | **Metadatos Técnicos + Identificador** | Interés legítimo de seguridad y auditoría (Art. 6.1.f) |
| **Estado en Cliente (Navegador)** | `kronlearn.auth` (`accessToken`, `refreshToken`), `kronlearn.user`, `profile`, `perfil_segmento`, `last_evaluation`, `token` | `frontend/kronlearn-app` (`localStorage` en `token.store.ts`, `user.store.ts`, `dashboard.page.ts`, `actividad.api.ts`) | **Credencial + PII en Cliente** | Requiere migración a cookies `HttpOnly` |

---

## 2. Mapa de Flujos de Datos (Internos y Externos)

```mermaid
flowchart LR
    U["Estudiante (Angular 20 SPA/SSR)"] -->|HTTPS + JWT / Cookies| AUTH["auth-service (user_kronlearn_db)"]
    U -->|HTTPS + Bearer JWT| API["Microservicios FastAPI (8001-8030)"]
    API -->|SQLAlchemy / psycopg| DB[("PostgreSQL kronlearn_db (30 tablas)")]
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
