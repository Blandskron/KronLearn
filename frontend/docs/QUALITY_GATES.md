# Quality Gates — `kronlearn-frontend`

Criterios obligatorios de validación para `frontend/kronlearn-app`:

1. **Typecheck estricto:** `npm --prefix frontend/kronlearn-app run typecheck` (`exit 0`).
2. **Pruebas unitarias (Vitest):** `npm --prefix frontend/kronlearn-app exec ng -- test --watch=false` (`100%` en verde).
3. **Compilación Producción + SSR:** `npm --prefix frontend/kronlearn-app run build` (`exit 0`, `0` errores SSR).
4. **Seguridad y Gobernanza:**
   - Cero secretos o API keys en `environment*.ts`.
   - Cero `innerHTML` en renderizado de contenido IA (`LessonRendererComponent` usa AST tipado).
   - Validación MIME `application/pdf` antes de previsualizar certificados.
   - `npx --yes kronforge validate .` en estado `PASS` (`0` errores, `0` advertencias).

```bash
npm --prefix frontend/kronlearn-app run typecheck
npm --prefix frontend/kronlearn-app exec ng -- test --watch=false
npm --prefix frontend/kronlearn-app run build
npx --yes kronforge validate .
```
