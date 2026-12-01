# Roadmap de KronLearn (`ROADMAP.md`)

Este roadmap define los ciclos de evolución de **KronLearn** a partir de su arquitectura base (`v1.0.0`). Cada ciclo detalla dependencias, tareas, pruebas y criterios de aceptación.

---

## Ciclo 1: Base de Datos Universal y Configuración Dinámica de IA (`db/`)
- **Prioridad**: Alta | **Dependencias**: Esquema inicial `db/alembic/versions/0001_initial_unified_schema.py`.
- [ ] **1.1 Migración Alembic `0002_universal_ai_config`**:
  - Añadir tabla `ai_provider_configs` (`id`, `capability`, `provider_type`, `base_url`, `model_name`, `is_active`, `priority`, `rate_limit_rpm`) referenciando credenciales por nombre de variable de entorno (sin almacenar secretos en BD).
  - Añadir `generation_metadata` (JSON) y `parent_course_id` en `courses` para versionado de rutas recalibradas.
- [ ] **1.2 Validación de integridad y reversibilidad**:
  - Verificar `alembic upgrade head` y `alembic downgrade -1` preservando datos existentes.
- **Pruebas y Criterios de Aceptación**:
  - `PYTHONPATH=db python -m pytest db/tests -v` pasa al 100% con migraciones reversibles.

---

## Ciclo 2: Gateway de IA Agnóstico de Proveedores (`backend/kronlearn-shared`)
- **Prioridad**: Alta | **Dependencias**: Ciclo 1.
- [ ] **2.1 Abstracción `LLMProvider` y `LLMGateway`**:
  - Implementar `OpenAICompatibleProvider` (compatible con **Ollama** local, **Groq**, **vLLM** y **OpenRouter**), `GeminiProvider` opcional y `DeterministicFallbackProvider`.
  - Configuración dinámica mediante variables de entorno (`LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_FALLBACK_CHAIN`).
- [ ] **2.2 Resiliencia, Límites y Validación Estructurada**:
  - Reintentos con backoff exponencial ante `429`/`5xx`/timeouts, *circuit breaker* y conmutación automática en `LLM_FALLBACK_CHAIN`.
  - Validación estricta Pydantic v2 con auto-reparación de JSON y registro en `AITraceEntry`.
- **Pruebas y Criterios de Aceptación**:
  - Tests unitarios verificando conmutación automática `Groq (429)` → `Ollama local` → `DeterministicFallbackProvider` sin fallar la petición.

---

## Ciclo 3: Integración del Gateway en los Servicios de IA (`backend/`)
- **Prioridad**: Alta | **Dependencias**: Ciclo 2.
- [ ] **3.1 `kronlearn-learner-profile-service`**: Adoptar `LLMGateway` para generación de escenarios diagnósticos universales.
- [ ] **3.2 `kronlearn-curriculum-service`**: Adoptar `LLMGateway` para diseño y recalibración de `CourseBlueprint` y `RubricSpec`.
- [ ] **3.3 `kronlearn-evaluation-service`**: Adoptar `LLMGateway` para evaluación ponderada por rúbricas y generación formativa.
- [ ] **3.4 `kronlearn-coaching-service`**: Adoptar `LLMGateway` para acompañamiento conversacional multi-turno.
- **Pruebas y Criterios de Aceptación**:
  - Las suites `pytest` de los 4 servicios pasan contra mocks de **Groq**, **Ollama** (`qwen2.5:7b` / `llama3.1:8b`) y en modo offline.

---

## Ciclo 4: Despliegue Local Open-Weight y Validación E2E Multi-Temática (`deploy/`, `frontend/`)
- **Prioridad**: Media | **Dependencias**: Ciclo 3.
- [ ] **4.1 Perfil de inferencia local en `deploy/docker-compose.yml`**: Añadir servicio opcional `ollama` (`profiles: ["local-ai"]`) para operación 100% autónoma sin APIs externas.
- [ ] **4.2 Suite E2E Multi-Temática**: Validar el flujo completo (Perfilamiento → Curso → Nivel → Evaluación por Rúbrica → Recalibración → Certificado PDF) en 5+ temáticas (`Inteligencia Artificial`, `Programación`, `Matemáticas`, `Ciencias`, `Idiomas`, `Liderazgo`).
- **Pruebas y Criterios de Aceptación**:
  - Todas las suites backend, `npm run build` en `frontend/kronlearn-app` y flujo E2E multi-temática en verde.
