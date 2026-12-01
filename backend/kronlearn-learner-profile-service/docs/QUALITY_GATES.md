# Quality Gates — `kronlearn-learner-profile-service`

1. `/profile/init` genera escenarios contextualizados al `target_topic` ingresado.
2. `/profile/answers` emite `profile.learner_profile_ready` en `outbox_events`.
3. `/profile/update-from-ia` rechaza JWT de usuario (`401`) y requiere `X-API-KEY` válida.

```bash
PYTHONPATH=backend/kronlearn-learner-profile-service python -m pytest backend/kronlearn-learner-profile-service/tests -v
```
