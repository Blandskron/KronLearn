# Documentación Técnica — `evaluation`

## Endpoints

| Método | Ruta | Auth / RBAC | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad y verificación de BD (`SELECT 1`) |
| `POST` | `/api/v1/evaluation/evaluate-rubric` (alias `/evaluate`) | KronIAM Bearer | Evalúa evidencia contra rúbrica del servidor y emite `EvaluationAndAdaptationSignal` (sin `target_agent`) |
| `POST` | `/api/v1/evaluation/internal/questions/generate` | KronIAM Bearer (`service.levels`) o `X-API-KEY` de `QUESTION_GENERATION_ALLOWED_SERVICES` (`levels`) | Escribe las preguntas de un nivel (`QuestionGenerationRequestContract` → `QuestionGenerationResultContract`). Sin modelo o al vencer `QUESTION_GENERATION_TIMEOUT_SECONDS` responde `source=fallback` sin preguntas. Reemplaza a `generate-level` (retirado) |
| `GET` | `/api/v1/evaluation/evaluations/me` | KronIAM Bearer | Historial paginado (`limit`, `offset`) de evaluaciones del usuario |
| `GET` | `/api/v1/evaluation/evaluations/{evaluation_id}` | KronIAM Bearer (propietario o revisor) | Detalle de una evaluación persistida |
| `GET` | `/api/v1/evaluation/ai-transparency` | Pública | Aviso de transparencia IA (EU AI Act Art. 50 / GDPR Art. 22) |
| `POST` | `/api/v1/evaluation/appeal` | KronIAM Bearer (propietario) | Solicita revisión humana sobre una evaluación propia (`404`/`403` si no existe o es ajena) |
| `GET` | `/api/v1/evaluation/appeals` | KronIAM Bearer | Lista apelaciones propias (o cola global filtrable para `admin`, `instructor`, `reviewer`) |
| `PATCH` | `/api/v1/evaluation/appeals/{appeal_id}` | KronIAM Bearer (`admin`, `instructor`, `reviewer`) | Resuelve una solicitud de revisión humana (`approved`, `rejected`, `resolved`) |
| `GET` | `/api/v1/evaluation/analytics/competencies` | KronIAM Bearer | Analítica real de competencias y riesgo de retención basada en evaluaciones |
| `POST` | `/api/v1/evaluation/peer-review` | KronIAM Bearer (bloquea auto-revisión) | Persiste una revisión entre pares en `peer_reviews` (`404`/`403`) |
| `GET` | `/api/v1/evaluation/peer-reviews` | KronIAM Bearer | Lista revisiones entre pares por `evaluation_id` o emitidas por el usuario |
| `GET` | `/api/v1/evaluation/internal/privacy/export/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Exportación DSAR interna (`evaluations`, `evaluation_appeals`, `debate_answers`, `peer_reviews`) |
| `DELETE` | `/api/v1/evaluation/internal/privacy/erasure/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Supresión DSAR interna de datos personales |
| `GET` | `/api/v1/forum/current` | KronIAM Bearer | Debate comunitario activo (opcional `?topic=...` con comodines escapados) |
| `POST` | `/api/v1/forum/current/answer` | KronIAM Bearer | Publica respuesta JSON (`DebateAnswerCreate`, `content >= 2`) |
| `POST` | `/api/v1/forum/prompts` | KronIAM Bearer (`admin`, `instructor`, `reviewer`) | Crea un nuevo debate comunitario activo |
| `DELETE` | `/api/v1/forum/answers/{answer_id}` | KronIAM Bearer (propietario o moderador) | Elimina una respuesta de debate (`204 No Content`) |

## Modelos de Datos (`app/models/evaluation.py`)
- `EvaluationRecord` (`evaluations`): `id` sincronizado con `EvaluationAndAdaptationSignal.evaluation_id`; índices en `user_ref`, `course_id`.
- `EvaluationAppealRecord` (`evaluation_appeals`): migración `0011_eval_appeals_peer_reviews`; índices en `evaluation_id`, `user_ref`.
- `PeerReviewRecord` (`peer_reviews`): migración `0011_eval_appeals_peer_reviews`; índices en `evaluation_id`, `reviewer_ref`.
- `DebatePromptRecord` (`debate_prompts`) y `DebateAnswerRecord` (`debate_answers`).

## Consentimiento de IA externa
`POST /evaluation/evaluate-rubric` consulta `ai_external_processing` con `ConsentChecker` (`PROFILE_URL`, autenticando con `svc-evaluation` o la clave `evaluation:` de `INTERNAL_API_KEYS`). Sin ese consentimiento, la entrega se evalúa solo con modelos locales o el evaluador determinista. La generación de preguntas no recibe datos del estudiante (solo tema, título y objetivos del nivel) y no lo consulta.
