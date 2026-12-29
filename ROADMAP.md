# Roadmap de KronLearn (`ROADMAP.md`)

Única hoja de ruta oficial del ecosistema **KronLearn**. Contiene exclusivamente las tareas pendientes hacia `v1.0.0`; el historial completo de etapas cerradas (migración y validación operativa en vivo contra KronIAM `1.1.0` con marca propia `first_party` y registro abierto, cuentas de servicio/agente `client_credentials` + `subject_type`, retiro de `kronlearn-auth-service` y RS256/`PyJWT`, consolidación de documentación en 1 archivo por tema, calidad continua de frontend/CI y limpieza de módulos) vive en [`CHANGELOG.md`](CHANGELOG.md).

---

## Etapa 1 — Multi-Organización y Escalado Multi-Réplica
- [ ] **Aislamiento multi-organización (B2B/instituciones)**: propagar `organization` (ya presente en `AuthUser` y `UserStore`) al catálogo de cursos, rankings y consola de administración cuando se habiliten múltiples organizaciones.
- [ ] **Escalado multi-réplica**: mover rate limiting y caché de ranking (hoy en memoria por réplica en `backend/gamification`) a Redis, fijar versiones exactas en `requirements.txt` de cada servicio y agregar tarea programada de avisos por racha en riesgo.

## Etapa 2 — Salida a Producción, Cumplimiento y Versión `1.0.0`
- [ ] **KronIAM en producción con TLS**: desplegar KronIAM detrás de Caddy/TLS con PostgreSQL dedicado y SMTP real ([guía oficial](https://github.com/Blandskron/KronIAM/blob/main/docs/guias/produccion.md)), bloquear `/console/` y `/django-admin/` hacia internet, definir `KRONIAM_ALLOWED_ORGANIZATIONS` / `KRONIAM_ADMIN_SUBS` y retirar `INTERNAL_API_KEYS` estáticas en favor exclusivo de `svc-*`.
- [ ] **Cierre jurídico/organizacional de privacidad**: completar las obligaciones humanas pendientes listadas en [`PRIVACY.md`](PRIVACY.md) (Controller/Processor, DPO, DPA/SCCs o modo `strict-local`, textos legales, DPIA ISO 29134 y protocolo de brechas 72 h).
- [ ] **Revisión humana de certificados heredados**: ejecutar el informe SQL documentado en [`RUNBOOK.md`](RUNBOOK.md) sobre certificados emitidos en cursos de autoría anteriores al Ciclo 0 y decidir su vigencia.
- [ ] **Lanzamiento `v1.0.0`**: congelar contratos, cerrar `CHANGELOG.md` y promover `develop` a `main` con revisión obligatoria.
