# Documentación Técnica — `gamification`

## Arquitectura
- `app/api/v1/routes.py`: router delgado (autenticación, validación, códigos HTTP).
- `app/services/points_service.py`: reglas de puntos; cada movimiento es una transacción atómica.
- `app/services/streak_service.py`: rachas persistentes derivadas de eventos de estudio, con zona horaria del usuario.
- `app/services/tiers.py`: catálogo de rangos e insignias de rango (única fuente en el ecosistema).
- `app/services/notifier.py`: avisos a `notifications-service` después del commit (`badge_awarded`, `streak_lost`), validados con `NotificationSendContract` y enviados con `kronlearn_shared.http.send_notification`.
- `app/repositories/points_repository.py`: acceso a datos (bloqueo de fila, ledger, historial, ranking).
- `app/repositories/progress_repository.py`: rachas, días de estudio e insignias (inserciones idempotentes con `RETURNING`).
- `app/db/session.py`: engine perezoso (`URL.create`, `pool_pre_ping`); sin efectos al importar.
- Errores: `install_error_handlers` de `kronlearn-shared` (contrato `ErrorResponse` con `error_code`, `message`, `trace_id` y `detail` por compatibilidad).

## Endpoints

| Método | Ruta | Auth | Contrato |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | `HealthResponse` / `ReadyResponse` (`503` si la BD no responde) |
| `GET` | `/api/v1/gamification/points/me` | KronIAM Bearer | `PointsBalanceContract` (`user_ref`, `total_points`, `tier`, `next_tier`, `points_to_next_tier`, `tier_progress`; compatible con 1.x) |
| `GET` | `/api/v1/gamification/badges/me` | KronIAM Bearer | `BadgesContract` (catálogo completo con `unlocked` y `awarded_at`) |
| `GET` | `/api/v1/gamification/points/me/history?limit&offset` | KronIAM Bearer | `PointsHistoryContract` (sin emisor ni actor) |
| `POST` | `/api/v1/gamification/points/add` | KronIAM Bearer (`admin`) | `{target_user_ref, points, reason, idempotency_key?}` → `PointsAwardResultContract` |
| `POST` | `/api/v1/gamification/points/add-internal` | KronIAM Bearer (`service.*`) o `X-API-KEY` | `PointsAwardContract` → `PointsAwardResultContract` |
| `GET` | `/api/v1/gamification/ranking?limit&offset` | KronIAM Bearer | `list[LeaderboardEntryContract]` (`handle` seudonimizado, `is_me`; empates comparten `rank`) |
| `GET` | `/api/v1/gamification/ranking/me` | KronIAM Bearer | `LeaderboardEntryContract` con la posición propia, aunque esté fuera de la página visible |
| `GET` | `/api/v1/gamification/ranking/admin?limit&offset` | KronIAM Bearer (`admin`) | `[{rank, user_ref, handle, total_points}]` |
| `GET` | `/api/v1/gamification/streak/me` | KronIAM Bearer (+ `X-Timezone` opcional) | `StreakStatusOut` (`current_streak`, `longest_streak`, `freeze_available`, `timezone`, `last_study_date`, `studied_today`, `at_risk`, `active_dates`) |
| `PUT` | `/api/v1/gamification/streak/settings` | KronIAM Bearer | `{timezone}` (IANA) → `StreakStatusOut`; `422` si la zona no existe |
| `POST` | `/api/v1/gamification/streak/events` | KronIAM Bearer (`service.*`) o `X-API-KEY` | `StudyEventContract` → `StudyEventResultContract` |
| `POST` | `/api/v1/gamification/streak/checkin` | KronIAM Bearer | **Obsoleto**: no suma días; solo guarda `timezone` si llega. Devuelve `StreakStatusOut` |
| `GET` | `/api/v1/gamification/preferences/me` | KronIAM Bearer | `GamificationPreferencesContract` (`show_in_leaderboard`, `true` por defecto) |
| `PUT` | `/api/v1/gamification/preferences/me` | KronIAM Bearer | `GamificationPreferencesContract` → la preferencia guardada; invalida la caché del ranking de la réplica |
| `GET` | `/api/v1/gamification/internal/users/{user_ref}/export` | KronIAM Bearer (`service.*`) o `X-API-KEY` | `GamificationExportContract` (saldo, preferencias, ledger sin `actor_ref`, insignias, racha, días de estudio, rechazos) |
| `DELETE` | `/api/v1/gamification/internal/users/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | `GamificationErasureResultContract` (`deleted` por tabla, `actor_refs_redacted`). Idempotente: un usuario sin datos devuelve ceros |
| `GET` | `/api/v1/gamification/internal/leaderboard/hidden-handles` | KronIAM Bearer (`service.*`) o `X-API-KEY` | `HiddenLeaderboardHandlesContract` (`handles` seudonimizados; lo usa la liga semanal de `challenges-service`) |

Todos los endpoints autenticados del estudiante tienen límite por usuario (ventana deslizante de 60 s, por réplica): lecturas `RATE_LIMIT_READS_PER_MINUTE` (120) y escrituras `RATE_LIMIT_WRITES_PER_MINUTE` (20). Al superarlo responden `429`.
`nginx` del frontend responde `403` a `points/add-internal`, `internal/` y `streak/events`: solo se llaman entre servicios.

`/docs`, `/redoc` y `/openapi.json` se deshabilitan con `APP_ENV=prod`.

## Reglas de puntos
- **Ledger**: cada movimiento se inserta en `points_transactions` (delta pedido y aplicado, saldo resultante, `source`, `source_ref`, `reason`, `issuer_service`, `actor_ref`, `idempotency_key`) en la misma transacción que actualiza `user_points`. Invariante: la suma de `delta_applied` por usuario es igual a `total_points`.
- **Concurrencia**: la fila de `user_points` se bloquea con `SELECT … FOR UPDATE`; no hay actualizaciones perdidas.
- **Idempotencia persistente**: única por `(issuer_service, user_ref, idempotency_key)`. Un reenvío responde `duplicate: true` y `applied_delta: 0`. Un fallo revierte la transacción completa y no consume la clave. Sin `idempotency_key` se acepta (contrato 1.x) pero se registra una advertencia.
- **Emisor**: se identifica por el rol `service.<nombre>` del token `client_credentials` de KronIAM (o por el prefijo `levels:…` de `INTERNAL_API_KEYS`; entradas sin prefijo → `unknown`). Los ajustes administrativos usan `issuer_service = admin` y guardan `actor_ref`.
- **Saldo**: nunca baja de 0; la respuesta informa `requested_delta` y `applied_delta`. `delta_points` se mantiene como alias obsoleto de `applied_delta`.
- **Tope diario por emisor**: un servicio no puede sumar más de `POINTS_DAILY_CAP_PER_ISSUER` XP (2000) a un mismo usuario por día UTC. Se cuentan los `delta_applied` positivos del día; el control se hace con la fila del saldo bloqueada, así que no se puede saltar con peticiones concurrentes. Si un movimiento lo supera, no se aplica nada: se guarda el intento en `points_award_rejections` (`reason = daily_cap`), se registra una advertencia y se responde `429` con `Retry-After` hasta la medianoche UTC (el cliente compartido no reintenta esperas de más de 30 s). Los ajustes administrativos y los descuentos no tienen tope. `0` lo desactiva.
- **Ajuste administrativo**: `reason` (3–255) y `target_user_ref` obligatorios; `|points| ≤ ADMIN_ADJUSTMENT_LIMIT` (5000 por defecto).
- **Rangos**: nivel `L` desde `(L-1) × POINTS_PER_TIER` puntos: Explorador 0, Practicante 5000, Especialista 10.000, Estratega 15.000, Maestro 20.000.
- **Insignias**: al alcanzar un rango se guarda su insignia (`BADGE-TIER-{L}-{NOMBRE}`) en la misma transacción del movimiento, una sola vez por usuario. Se conservan aunque el saldo baje. Si un movimiento salta varios rangos, se guardan todas y se envía un único aviso por el mayor.
- **Ranking público**: nunca expone `user_ref`; `handle = pseudonymize_ref(user_ref, PII_PSEUDONYM_SALT)`, la misma sal que `challenges-service`. Ranking de competición con `RANK()`: los empates comparten posición (1, 2, 2, 4); dentro de un empate la lista se ordena por `user_ref` ascendente (índice `ix_user_points_ranking`). `GET /ranking/me` calcula `1 + usuarios con más XP`. Los usuarios con `hidden_from_leaderboard` no aparecen en las páginas ni cuentan para la posición de los demás; `GET /ranking/me` les devuelve su posición estimada entre los visibles con `hidden: true`. Las páginas públicas se guardan en caché `RANKING_CACHE_SECONDS` (30 s) por réplica, sin datos del lector (`is_me` se calcula aparte); un movimiento de puntos en la réplica la invalida.

## Rachas
- Solo cuentan eventos de estudio emitidos por servicios: `add-internal` con `source` en `STUDY_SOURCES` (`level_passed`, `course_completed`, `duel_result`, `activity_completed`) o `POST /streak/events`. Los ajustes administrativos y las migraciones no cuentan. El cliente no puede declarar estudio.
- El día se calcula en la zona horaria del usuario (`PUT /streak/settings`, o `X-Timezone` la primera vez); por defecto `STREAK_DEFAULT_TIMEZONE`. Usa `zoneinfo`, por lo que respeta los cambios de horario de verano.
- Día siguiente: +1. Días faltantes cubiertos por protectores: se consumen y la racha sigue. Si no alcanzan: la racha vuelve a 1 y, si era de al menos `STREAK_LOSS_NOTIFY_MIN` días, se notifica. Se gana un protector cada `STREAK_FREEZE_EVERY_DAYS` días seguidos, hasta `STREAK_FREEZE_MAX`.
- `GET /streak/me` muestra 0 si la racha ya está rota aunque aún no llegue el siguiente evento, y `at_risk` si sigue viva pero hoy no hay estudio.
- Un evento de un día anterior al último registrado queda como evidencia, pero no reescribe la racha.
- La pérdida se detecta al registrar el siguiente estudio (no hay tarea programada): el aviso llega cuando el estudiante vuelve.

## Privacidad (ARCO)
- `learner-profile-service` orquesta la exportación y la supresión: llama a `internal/users/{user_ref}/export` y `DELETE internal/users/{user_ref}` con su clave `profile:…`.
- La supresión borra, en una transacción, `user_badges`, `user_study_days`, `user_streaks`, `points_award_rejections`, `points_transactions` y `user_points` del usuario, y reemplaza por `erased` su `actor_ref` en ajustes que hizo como administrador a otros (el movimiento ajeno se conserva). Vacía la caché del ranking y registra el resultado sin `user_ref`.
- La exportación no incluye `actor_ref` (identidad de administradores).
- Retención: `db/scripts/retention_manager.py` consolida el ledger de más de 365 días en un movimiento `consolidated` por usuario (el saldo no cambia), borra días de estudio de más de 365 días y rechazos de más de 90.

## Configuración
- `APP_ENV` (o `ENV`): `dev` por defecto. Con `prod`/`production` el servicio no arranca sin `PII_PSEUDONYM_SALT` ni credenciales inter-servicio (`KRONIAM_SERVICE_CLIENT_ID`/`SECRET` + introspección, o `INTERNAL_API_KEYS`).
- `ADMIN_ADJUSTMENT_LIMIT`: límite absoluto por ajuste administrativo (por defecto `5000`).
- `RANKING_CACHE_SECONDS` (30; `0` la desactiva).
- `POINTS_PER_TIER` (5000), `STREAK_DEFAULT_TIMEZONE` (`UTC`, validada al arrancar), `STREAK_FREEZE_MAX` (2), `STREAK_FREEZE_EVERY_DAYS` (7), `STREAK_LOSS_NOTIFY_MIN` (3).
- `METRICS_TOKEN` (vacío: `/metrics` abierto solo en la red interna).
- `POINTS_DAILY_CAP_PER_ISSUER` (2000; `0` lo desactiva), `RATE_LIMIT_READS_PER_MINUTE` (120), `RATE_LIMIT_WRITES_PER_MINUTE` (20).
- `NOTIFICATIONS_URL` (`http://notifications:8005`) y `HTTP_TIMEOUT_SECONDS` (5). Las notificaciones usan `svc-gamification` (`service.gamification`) o la entrada `gamification:…` de `INTERNAL_API_KEYS`.

## Métricas (`GET /metrics`, formato Prometheus)
| Métrica | Etiquetas | Qué mide |
|---|---|---|
| `kronlearn_gamification_awards_total` | `issuer`, `source`, `outcome` | Movimientos recibidos: `applied`, `duplicate` (idempotencia), `daily_cap` (tope) o `error` |
| `kronlearn_gamification_points_awarded_total` | `issuer`, `source` | XP aplicados |
| `kronlearn_gamification_points_deducted_total` | `issuer`, `source` | XP descontados |
| `kronlearn_gamification_ranking_seconds` | `endpoint` (`ranking`, `ranking_me`) | Latencia del ranking dentro del servicio (histograma) |
| `kronlearn_gamification_ranking_cache_total` | `result` (`hit`, `miss`) | Uso de la caché del ranking |

Nunca se etiqueta por usuario. Con `METRICS_TOKEN` definido exige `Authorization: Bearer <token>`; nginx no expone `/metrics` hacia fuera. Los valores son por réplica.

## Prueba de carga del leaderboard (`loadtest/`)
Objetivo: p95 < 150 ms en `/ranking` y `/ranking/me` con 100.000 usuarios, en un entorno de pruebas.
1. `psql "$DATABASE_URL" -v users=100000 -f loadtest/seed_leaderboard.sql` (usuarios `load-*`, 2 % ocultos).
2. `python loadtest/make_tokens.py --count 500` → `tokens.json` y `tokens_map.json` (tokens opacos para stub RFC 7662 de pruebas).
3. Arrancar gamification con `RATE_LIMIT_READS_PER_MINUTE=0` (si no, el límite por usuario responde 429).
4. `docker run --rm -i --network <red del compose> -v "$PWD/loadtest:/scripts" -e BASE_URL=http://gamification:8002 -e TOKENS_FILE=/scripts/tokens.json grafana/k6 run /scripts/leaderboard.k6.js`. k6 falla si no se cumplen los umbrales.

`/ranking` se sirve casi siempre desde la caché de 30 s; `/ranking/me` cuenta cuántos visibles tienen más XP y es la consulta a vigilar (`ix_user_points_ranking`).

## Contrato con los consumidores
`kronlearn_shared.contracts.GAMIFICATION_ENDPOINTS` registra las rutas que usan otros servicios; `tests/test_contracts_provider.py` verifica que cada una existe con su método y sus modelos compartidos, y que las respuestas reales no traen campos fuera del contrato. Los consumidores construyen sus URL con `gamification_url` y validan sus payloads con `assert_matches_contract`.

## Modelos de Datos (`app/models/gamification.py`, espejo de `db/models/unified_schema.py`)
- `UserPoints` (`user_points`): `user_ref`, `total_points`, `last_updated`.
- `PointsTransaction` (`points_transactions`): ledger inmutable (migración `0012_points_ledger`).
- `UserStreak`, `UserStudyDay`, `UserBadge` (`user_streaks`, `user_study_days`, `user_badges`): migración `0013_gamification_progress`.
- `user_points.hidden_from_leaderboard` y `PointsAwardRejection` (`points_award_rejections`): migración `0014_gamification_privacy_abuse`.

## Limitaciones conocidas
Ver la hoja de ruta consolidada en [`ROADMAP.md`](../../../ROADMAP.md) (escalado multi-réplica con Redis y avisos proactivos de racha en riesgo).
