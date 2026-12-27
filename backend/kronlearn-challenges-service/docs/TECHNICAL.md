# Documentación Técnica — `kronlearn-challenges-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/health`, `/ready` | Pública | Observabilidad y verificación de conexión a DB (`503` si falla) |
| `GET` | `/api/v1/challenges/available` | KronIAM Bearer | Obtiene tema principal (`profile`) y cursos (`levels`) para proponer retos (degradación controlada) |
| `POST` | `/api/v1/challenges/send` | KronIAM Bearer | Crea reto (`201`), bloquea auto-retos (`400`) y duplicados pendientes (`409`), con rate limit (`429`) y notificación `challenge_received` |
| `PATCH` | `/api/v1/challenges/{challenge_id}/status` | KronIAM Bearer (participante) | Transiciona estado (`accepted`/`rejected` solo retado, `cancelled` solo retador, `completed` participantes) y notifica `challenge_status` |
| `GET` | `/api/v1/challenges/me` | KronIAM Bearer | Lista retos del usuario con paginación (`limit`, `offset`) y filtros (`role=all\|sent\|received`, `status`) |
| `POST` | `/api/v1/challenges/{challenge_id}/submit-score` | KronIAM Bearer (participante) | Persiste puntaje 1v1 (`409` en duplicado o tras `completed`), resuelve ganador/empate, autocompleta y otorga XP best-effort en `gamification` |
| `GET` | `/api/v1/challenges/leagues/weekly` | KronIAM Bearer | Ranking anonimizado (`pseudonymize_ref`) calculado sobre los últimos 7 días desde `challenge_duel_scores`. `points` es el puntaje de liga (suma de % de acierto), no XP. Los empates comparten `rank` (orden estable por `handle`) e `is_me` marca la fila de quien consulta. Excluye a quienes se ocultaron en gamification (`internal/leaderboard/hidden-handles`, caché de 60 s; si gamification falla se usa la última lista conocida y, sin ella, se muestra a todos con una advertencia en el log) |
| `POST` | `/api/v1/challenges/internal/erasure/{user_ref}` | `X-API-KEY` interna | GDPR Art. 17: seudonimiza referencias y redacta mensajes personales (bloqueado externamente en Nginx) |

> En `ENV=prod` / `production`, `/docs`, `/redoc` y `/openapi.json` se deshabilitan automáticamente.

## Modelos de Datos (`app/models/challenge.py` / `db/models/unified_schema.py`)
- `Challenge` (`challenges`): `id`, `challenger_ref`, `challenged_ref`, `topic`, `course_id`, `level_id`, `message`, `status` (`sent|accepted|rejected|cancelled|completed`), `created_at`, `updated_at`.
- `ChallengeDuelScore` (`challenge_duel_scores`, migración Alembic `0009`): `id`, `challenge_id` (FK `challenges.id` `ON DELETE CASCADE`), `user_ref`, `pseudonym_handle`, `correct_answers`, `total_questions`, `accuracy`, `submitted_at`, unique `(challenge_id, user_ref)`.

## Contratos Compartidos (`kronlearn-shared`)
- Avisos (`challenge_received`, `challenge_status`) con `NotificationSendContract` y `send_notification`: `message` legible, `challenge_id`, `topic`, `status` y el handle seudonimizado del otro participante (`challenger_handle`, `actor_handle`, `winner_handle`), nunca su `user_ref`. El texto libre del retador no viaja en el aviso: queda en el reto, donde la supresión lo redacta. Cada aviso lleva `idempotency_key` (`challenge:<id>:received`, `challenge:<id>:<estado>`), así `send_notification` reintenta sin duplicar. notifications acepta solo `INTERNAL_API_KEYS` (entrada `challenges:…`): `IA_CHALLENGES_TOKEN` ya no sirve para avisos.
- Definidos en `kronlearn_shared.contracts.challenges` (`ChallengeSendContract`, `ChallengeStatusUpdateContract`, `ChallengeOutContract`, `AvailableChallengesContract`, `ChallengeScoreSubmitContract`, `ChallengeDuelScoreContract`, `WeeklyLeagueEntryContract`).
