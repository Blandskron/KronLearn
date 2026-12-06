# AGENTS.md — `kronlearn-learner-profile-service`

## Responsabilidad del Servicio
Perfila al estudiante (`target_topic`, nivel previo, ritmo, banda etaria y estilo cognitivo) con escenarios diagnósticos dinámicos y expone el contrato `LearnerProfile`. Además gobierna la privacidad del ecosistema: aviso versionado, consentimientos, auditoría y derechos ARCO en cascada. Detalle en `docs/TECHNICAL.md`.

## Restricciones y Convenciones
- **Universalidad**: prohibido asumir temáticas o regiones fijas (ej. LATAM o liderazgo).
- **Consentimiento y edad**: `/profile/init` exige el consentimiento de perfilamiento y respeta `MIN_AGE`; nunca exponer la edad exacta (solo `age_band`).
- **Datos sensibles**: nombre y país se guardan cifrados (`FieldEncryptor`) y solo se descifran en la exportación ARCO del propio usuario.
- **Rutas internas**: las de `/privacy/internal/*` exigen la identidad de servicio de su lista (`*_ALLOWED_SERVICES`) y nginx no las expone.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-learner-profile-service python -m pytest backend/kronlearn-learner-profile-service/tests -v`.

## Al modificar el módulo
1. Todo nuevo atributo del perfil debe reflejarse en `LearnerProfile` (`kronlearn_shared.contracts`).
2. El estado del perfil vive en `learner_profiles.status` (`draft`/`diagnosed`); no se emiten eventos `profile.*` (retirados en `0015`). `outbox_events` queda para `privacy.user_erasure_requested`.
3. Un servicio nuevo con datos personales se agrega a la cascada ARCO (exportación y supresión) con su ruta `internal/privacy`.

## Criterios de aceptación
1. `/profile/init` genera escenarios contextualizados al `target_topic`; sin consentimiento responde `403 consent_required` y bajo la edad mínima `403 minimum_age`.
2. `/profile/answers` deja el perfil en `diagnosed` (`409 already_diagnosed` si ya lo estaba; `422 incomplete_diagnostic` si faltan escenarios).
3. `GET /api/v1/privacy/export` y `DELETE /api/v1/privacy/me` recorren los 9 servicios; los fallos quedan pendientes y `POST /privacy/internal/erasure/retry` los reintenta.
4. Las rutas internas rechazan otras identidades (`401`/`403`).
