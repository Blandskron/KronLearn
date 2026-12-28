# Roadmap de KronLearn (`ROADMAP.md`)

Única hoja de ruta oficial del ecosistema **KronLearn**. Contiene exclusivamente las tareas pendientes hacia `v1.0.0`; el historial completo de etapas cerradas (migración a KronIAM `1.1.0`, retiro de `kronlearn-auth-service` y RS256/`PyJWT`, consolidación de documentación, calidad continua de frontend/CI y limpieza de módulos) vive en [`CHANGELOG.md`](CHANGELOG.md).

---

## Etapa 1 — Validación Operativa Local de KronIAM
- [ ] **Prueba en vivo contra `blandskron/kroniam:1.1.0`**: levantar el stack local con `npm run up`, completar la contraseña del propietario mediante el enlace de primer arranque y validar login, `/auth/callback`, recarga F5 (`prompt=none`), roles (`admin`/`instructor`/`user`), cierre de sesión y revocación/suspensión inmediata.

## Etapa 2 — Identidad de Servicios, Multi-Organización y Escalado
- [ ] **Cuentas de servicio/agente en KronIAM 1.1.0**: migrar progresivamente `INTERNAL_API_KEYS` estáticas a `client_credentials` + `subject_type` de KronIAM para llamadas internas y tareas `ops`.
- [ ] **Aislamiento multi-organización (B2B/instituciones)**: propagar `organization` (ya presente en `AuthUser` y `UserStore`) al catálogo de cursos, rankings y consola de administración cuando se habiliten múltiples organizaciones.
- [ ] **Escalado multi-réplica**: mover rate limiting y caché de ranking (hoy en memoria por réplica en `backend/gamification`) a Redis, fijar versiones exactas en `requirements.txt` de cada servicio y agregar tarea programada de avisos por racha en riesgo.

## Etapa 3 — Salida a Producción, Cumplimiento y Versión `1.0.0`
- [ ] **KronIAM en producción con TLS**: desplegar KronIAM detrás de Caddy/TLS con PostgreSQL dedicado ([guía oficial](https://github.com/Blandskron/KronIAM/blob/main/docs/guias/produccion.md)), definir `KRONIAM_ALLOWED_ORGANIZATIONS` / `KRONIAM_ADMIN_SUBS` y evaluar `first_party = true` para experiencia de marca propia.
- [ ] **Cierre jurídico/organizacional de privacidad**: completar las obligaciones humanas pendientes listadas en [`PRIVACY.md`](PRIVACY.md) (Controller/Processor, DPO, DPA/SCCs o modo `strict-local`, textos legales, DPIA ISO 29134 y protocolo de brechas 72 h).
- [ ] **Revisión humana de certificados heredados**: ejecutar el informe SQL documentado en [`RUNBOOK.md`](RUNBOOK.md) sobre certificados emitidos en cursos de autoría anteriores al Ciclo 0 y decidir su vigencia.
- [ ] **Lanzamiento `v1.0.0`**: congelar contratos, cerrar `CHANGELOG.md` y promover `develop` a `main` con revisión obligatoria.
