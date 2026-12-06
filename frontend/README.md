# `kronlearn-frontend`

Aplicación web **Angular 20 (SPA + SSR)** de **KronLearn** (`kronlearn-app/`), diseñada para ofrecer una experiencia universal y agnóstica a la temática.

## Instalación y Ejecución

```bash
cd frontend/kronlearn-app
npm install
npm start          # Desarrollo local (http://localhost:4200)
npm run build      # Compilación producción + SSR
```

## Proxy y Entornos
- `src/environments/environment.ts`: Puertos locales (`8000`–`8030`).
- `src/environments/environment.prod.ts` + `nginx.conf`: Rutas unificadas `/api/<servicio>/`.

## Pruebas

```bash
cd frontend/kronlearn-app
npm run typecheck
npm run test:ci        # Vitest
npm run e2e            # Playwright (primera vez: npm run e2e:install)
npm run build
```

Documentación: [`docs/TECHNICAL.md`](docs/TECHNICAL.md) (rutas, arquitectura y pruebas) y [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md).
