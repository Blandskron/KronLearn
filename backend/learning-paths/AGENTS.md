# AGENTS.md — `learning-paths`

## Responsabilidad del Servicio
Cursos del estudiante y su progreso: materializa los `CourseBlueprint` de curriculum con preguntas escritas por evaluation, gestiona el catálogo de instructores (borrador, versiones, inscripción y revisión de certificados), corrige las evaluaciones en servidor y decide puntos y certificados. Detalle de rutas, decisiones D1–D4 y métricas en `docs/TECHNICAL.md`.

## Restricciones y Convenciones
- **Desbloqueo por curso**: el nivel 1 de cada curso empieza disponible; el bloqueo se calcula curso por curso, nunca entre cursos.
- **Clave solo en servidor**: nunca aceptar `correct_option` del cliente ni exponerla en `GET /levels/{id}/questions`; la corrección revela acierto y explicación, no la letra.
- **Lecturas sin escritura**: `GET /levels/me` y `/levels/me/summary` solo consultan.
- **Identidad de servicio**: las llamadas salientes autentican con `svc-levels` (`client_credentials`, rol `service.levels`) o el respaldo `levels:` de `INTERNAL_API_KEYS`; las rutas internas usan `require_service(...)` (`verify_internal_caller`; los tokens `IA_*` ya no se aceptan).
- **Catálogo**: lo publicado es inmutable; editar no altera las copias ni los intentos de los inscritos. El certificado de un curso de catálogo se emite solo tras la revisión del instructor.
- **Avisos**: la revisión de certificados avisa al autor y al estudiante con `app/services/notifier.py` (contrato compartido, `idempotency_key`, después de responder). Un aviso nunca condiciona ni revierte la operación.
- **Esquema**: las tablas se crean solo desde `db/` (Alembic); `app/models` es un espejo.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH="backend/learning-paths;backend/shared;db" python -m pytest backend/learning-paths/tests -v`.

## Al modificar el módulo
1. Toda ruta nueva hacia otro servicio se registra en `kronlearn-shared` (`*_ENDPOINTS`) con su contrato y prueba de proveedor.
2. Cualquier cambio en puntos o certificados respeta D1 (origen del curso), D3 (10 × 10 y promedio) y D4 (cursos solo de plantillas no certifican).
3. Una operación de mantenimiento se expone como ruta interna con identidad de servicio (`ops`) y como script idempotente en `app/scripts/`.

## Criterios de aceptación
1. Completar un curso no bloquea el nivel 1 de otro curso.
2. `GET /levels/{id}/questions` nunca incluye `correct_option` ni `explanation`; un nivel bloqueado responde `403 level_locked`.
3. Tres intentos por hora y nivel; el cuarto responde `429 attempt_cooldown` con `Retry-After`.
4. Materializar es idempotente (`201`/`200`), pide las preguntas a evaluation y marca el respaldo (`question_source`).
5. Un curso publicado aparece para los estudiantes; inscribirse crea su copia y republicar no cambia las copias existentes.
6. Las rutas internas rechazan otras identidades (`401`/`403`) y `/metrics` no expone `user_ref`.
7. Abrir, reabrir, rechazar y aprobar una revisión envía un aviso válido según `NotificationSendContract`; si notifications falla, la revisión queda resuelta igual.
