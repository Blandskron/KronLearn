# Quality Gates — `kronlearn-frontend`

1. `npm run build` compila browser y SSR sin errores (`exit code 0`).
2. `environment*.ts` no contiene `apiKeys` ni secretos internos.
3. `AuthGuard`, `AdminGuard` y `errorInterceptor` redirigen a `/login` y no destruyen sesión en `404`.
4. Cero menciones a marcas o nombres internos heredados.

```bash
cd frontend/kronlearn-app && npm run build
```
