# AGENTS.md — `kronlearn-frontend`

## Rol del Componente
Interfaz de usuario unificada de **KronLearn** construida con Angular 20 (standalone components, Signals, SSR).

## Restricciones y Convenciones
- **Cero secretos en cliente**: Prohibido almacenar API keys internas en `environment*.ts` o enviar `x-api-key` desde el navegador.
- **Transparencia IA**: No exponer cantidad de agentes, nombres internos ni topología del motor adaptativo en textos, rutas o componentes.
- **Autenticación y Sesión**:
  - Tokens en `tokenStore()` (`kronlearn.auth`); usuario persistido en `UserStore` (`kronlearn.user`).
  - Toda redirección de sesión inválida apunta a `/login`.
  - Nunca limpiar `localStorage` ante respuestas `404` en `error.interceptor.ts`.
- **Prohibido simular métricas**: No usar `Math.random()` para puntuaciones, coincidencias o tiempos de estudio.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Verificar compilación completa tras cada cambio con `cd frontend/kronlearn-app && npm run build`.
