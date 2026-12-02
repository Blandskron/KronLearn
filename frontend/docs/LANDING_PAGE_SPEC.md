# LANDING_PAGE_SPEC — Especificación de Landing Page Pública, SEO y Conversión

> **Estado actual:** `src/app/features/landing/landing.page.ts` (150 líneas) implementa un MVP funcional, pero el `Dockerfile` actual sobrescribe `dist/kronlearn/browser/index.html` con `login/index.html`, impidiendo que el SSR/SSG sirva la landing correctamente en Docker, y faltan secciones clave, ilustraciones SVG, FAQ, footer completo, `robots.txt`, `sitemap.xml` y metadatos Schema.org.

---

## 1. Arquitectura de Secciones (Ciclo 4)

| # | Sección | Propósito y Contenido Real | Regla de Veracidad |
|---|---|---|---|
| 1 | **Header Responsive (`kl-public-layout`)** | Logo `KRONLEARN`, navegación ancla (`Cómo funciona`, `Disciplinas`, `Certificación`, `FAQ`), enlace `/verify`, toggle tema (`light`/`dark`), botones `Iniciar sesión` y `Comenzar gratis`. | Sin enlaces rotos; menú móvil accesible con CDK FocusTrap. |
| 2 | **Hero Principal** | Propuesta de valor clara: *"Aprende cualquier disciplina con rutas adaptativas diseñadas para tu ritmo"*, CTAs primarios (`/register`, `/login`) e ilustración `hero-adaptive-learning.svg` + mascota `kroni-welcome.svg`. | Cero métricas inventadas ni promesas fuera del alcance real. |
| 3 | **Demostración Visual del Producto** | Vista previa interactiva (sin login) de cómo se estructura un curso universal en módulos, lecciones, práctica SM-2 y rúbrica. | Claramente etiquetada como vista demostrativa del producto. |
| 4 | **Cómo Funciona (3 Pasos)** | 1) Diagnóstico de perfil y meta libre → 2) Ruta y contenidos generados por IA → 3) Evaluación formativa y certificado verificable. | Refleja el flujo real `profile/init` → `curriculum/levels` → `evaluation/certificates`. |
| 5 | **Explorador Multidisciplinario** | Selector interactivo de ejemplos reales de distintas áreas (Programación, Finanzas, Física, Idiomas, Liderazgo, Diseño) demostrando que KronLearn no está limitado a categorías fijas. | Iconografía SVG `64x64` de `ICONOGRAPHY.md`. |
| 6 | **Beneficios, Evaluación por Rúbricas y Certificados Verificables** | Bento Grid explicando repaso espaciado (SM-2), feedback por rúbricas y credenciales W3C VC 2.0 / SHA-256 con enlace directo a `/verify`. | Basado en las capacidades reales implementadas en `certificates` y `evaluation`. |
| 7 | **Transparencia sobre Inteligencia Artificial** | Explicación clara de cómo se utiliza IA para personalizar rutas y evaluaciones, sin exponer arquitectura ni topología interna de agentes, con aviso de revisión humana/verificación. | Cumple `AGENTS.md` Regla 3. |
| 8 | **Preguntas Frecuentes (FAQ)** | Acordeón accesible (`<button aria-expanded>`) cubriendo gratuidad Open Source (MIT), privacidad, verificación de certificados y disciplinas soportadas. | Sin testimonios falsos ni logotipos de clientes no autorizados. |
| 9 | **Footer Completo** | Enlaces a producto, verificación (`/verify`), repositorio Open Source MIT, privacidad (`/settings/privacy`), términos y aviso de transparencia IA. | Estructura semántica `<footer>` con columnas responsive. |

---

## 2. SEO Técnico y Renderizado

- **Fix P0 en `Dockerfile`:** Eliminar `cp dist/kronlearn/browser/login/index.html dist/kronlearn/browser/index.html || true` para servir el HTML prerenderizado real de `/` (Landing).
- **Indexación Selectiva:**
  - `robots.txt` (`public/robots.txt`): `Allow: /`, `Allow: /verify`, `Disallow: /dashboard`, `Disallow: /profile`, `Disallow: /admin`, `Disallow: /cursos`, `Disallow: /api/`.
  - `sitemap.xml` (`public/sitemap.xml`): solo rutas públicas canónicas (`/`, `/verify`).
  - Meta `<meta name="robots" content="noindex, nofollow">` automático en todas las rutas autenticadas y de auth (`/login`, `/register`).
- **Metadatos Dinámicos (`Title` + `Meta` en Angular):** `<title>`, `description`, `canonical`, Open Graph (`og:title`, `og:description`, `og:type`, `og:image`), Twitter Cards y JSON-LD `Schema.org` (`SoftwareApplication` / `EducationalOrganization` verificable).
- **Objetivos Core Web Vitals en Landing:** LCP ≤ 2.5s, INP ≤ 200ms, CLS ≤ 0.1, Lighthouse SEO = 100, Accessibility = 100.
