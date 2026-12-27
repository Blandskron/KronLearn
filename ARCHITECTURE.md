# Arquitectura de KronLearn

## 1. Principios Arquitectónicos
- **Estructura Raíz**: `backend/` (microservicios y `kronlearn-shared`), `frontend/` (aplicaciones UI), `deploy/` (despliegue y orquestación) y `db/` (esquemas, inicialización y migraciones Alembic).
- **Modularidad por Bounded Context**: Cada microservicio en `backend/` gestiona exclusivamente la lógica de negocio de su dominio mediante APIs REST versionadas (`/api/v1/*`), sin ejecutar DDL en tiempo de ejecución ni consultar tablas de otros dominios directamente.
- **Gobernanza Centralizada de Datos (`db/`)**: La creación, inicialización y migración de tablas reside exclusivamente en `db/` mediante **Alembic**.
- **Universalidad Temática**: El modelo curricular y de perfilamiento (`backend/kronlearn-shared` + `db/`) es agnóstico a la temática, permitiendo diseñar, evaluar y certificar cursos dinámicos sobre cualquier área de conocimiento.
- **Transparencia de Inteligencia Artificial**: Los motores internos colaboran mediante contratos Pydantic v2 versionados (`LearnerProfile`, `CourseBlueprint`, `RubricSpec`, `EvaluationAndAdaptationSignal`) sin exponer su cantidad ni estructura interna al usuario final.
- **Resiliencia y Observabilidad**: Todos los servicios implementan `/health`, `/ready`, logging estructurado JSON y propagación de `X-Trace-ID` mediante `CorrelationIdMiddleware`.
- **Dos orígenes de cursos**: los personalizados (curriculum diseña el `CourseBlueprint`, learning-paths lo materializa con preguntas de evaluation) y los del catálogo de instructores (versiones publicadas e inmutables; cada estudiante inscrito recibe su copia y el certificado pasa por la revisión del instructor).

## 2. Diagrama de Flujo Adaptativo

```mermaid
flowchart LR
    FE["frontend/kronlearn-app<br/>(Angular 20 + Nginx)"] -->|"OIDC + PKCE S256"| IAM["KronIAM (blandskron/kroniam:1.1.0 · 8080)"]
    FE --> PROF["kronlearn-learner-profile-service (8001)"]
    PROF -.->|"Introspección RFC 7662"| IAM
    PROF -->|"LearnerProfile + Outbox"| CURR["kronlearn-curriculum-service (8007)"]
    CURR -->|"CourseBlueprint + RubricSpec"| LP["kronlearn-learning-paths-service (8003)"]
    CURR --> ACT["kronlearn-activities-service (8004)"]
    LP -->|"Preguntas por nivel"| EVAL["kronlearn-evaluation-service (8006)"]
    INST["Instructores (catálogo)"] -->|"Versiones publicadas"| LP
    LP -->|"Lecturas por lección"| ACT
    ACT --> EVAL
    EVAL -->|"EvaluationAndAdaptationSignal"| PROF
    EVAL -->|"Recalibración dinámica"| CURR
    EVAL --> COACH["kronlearn-coaching-service (8020)"]
    LP --> GAM["kronlearn-gamification-service (8002)"]
    LP --> CERT["kronlearn-certificates-service (8008)"]
    CHAL["kronlearn-challenges-service (8030)"] & GAM & LP -->|"NotificationSendContract"| NOTIF["kronlearn-notifications-service (8005)"]
    PROF -->|"Exportación y supresión ARCO"| NOTIF
```

## 3. Proveedores de Inteligencia Artificial (`LLMGateway`)
Para garantizar independencia de proveedores comerciales, `backend/kronlearn-shared` implementa un `LLMGateway` unificado compatible con:
- **Inferencia Local (Open-Weight vía Ollama / vLLM)**: `qwen2.5:7b`, `qwen2.5-coder:7b`, `llama3.1:8b`, `gemma2:9b`, `mistral`.
- **APIs Gratuitas**: **Groq** (`https://api.groq.com/openai/v1`), **Google AI Studio (Gemini)** y **OpenRouter**.
- **Respaldo Determinista**: `DeterministicFallbackProvider` ante indisponibilidad de red o límites de tasa.

## 4. Seguridad
- **OpenID Connect con KronIAM (`blandskron/kroniam:1.1.0`)**: el frontend utiliza Authorization Code + **PKCE `S256`**, `state`, `nonce` y verificación de `iss` (RFC 9207); los microservicios FastAPI validan tokens de acceso opacos mediante **introspección RFC 7662** (caché ≤ 60 s acotado a `exp`), validando audiencia (`resource`), `subject_type` y roles acotados a `organization`.
- **API Keys Inter-Servicio** (`APIKeyValidator` con `hmac.compare_digest`).
- **CORS estricto** (`build_cors_config`).
