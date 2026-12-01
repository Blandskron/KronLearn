# Documentación Técnica — `kronlearn-evaluation-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad del servicio |
| `POST` | `/api/v1/evaluation/evaluate-rubric` (alias `/evaluate`) | JWT | Evalúa evidencia contra `RubricSpec` y emite `EvaluationAndAdaptationSignal` |
| `POST` | `/api/v1/evaluation/generate-level` | JWT | Genera preguntas formativas sobre cualquier temática |
| `GET` | `/api/v1/evaluation/evaluations/me` | JWT | Historial de evaluaciones del usuario |
| `GET` | `/api/v1/forum/current` | JWT | Debate comunitario activo (opcional `?topic=...`) |
| `POST` | `/api/v1/forum/current/answer` | JWT | Publica respuesta JSON (`DebateAnswerCreate`) |

## Modelos de Datos (`app/models/evaluation.py`)
- `EvaluationRecord` (`evaluations`)
- `DebatePromptRecord` (`debate_prompts`)
- `DebateAnswerRecord` (`debate_answers`)
