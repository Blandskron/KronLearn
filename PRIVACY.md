# Privacidad y Protección de Datos (`PRIVACY.md`)

## Principios de Privacidad en KronLearn
- **Minimización de datos**: Solo se recopilan los datos necesarios para autenticación (`kronlearn-auth-service`), perfilamiento cognitivo (`kronlearn-learner-profile-service`) y seguimiento académico.
- **Aislamiento por usuario**: Todos los endpoints de progreso, evaluaciones, acompañamiento y notificaciones filtran estrictamente por el identificador autenticado (`user_ref` extraído del JWT RS256).
- **Transparencia y ética IA**: Los filtros éticos integrados (`apply_bias_guard`) evitan retroalimentación sesgada o desmotivadora.
- **Trazabilidad sin exposición de PII innecesaria**: Los logs JSON propagan `X-Trace-ID` sin registrar contraseñas ni tokens Bearer.

## Contacto
Para consultas sobre privacidad o eliminación de datos: `legal@blandskron.com`.
