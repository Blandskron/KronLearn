import { RenderMode, ServerRoute } from '@angular/ssr';

/**
 * 🌐 Configuración del SSR / Static Rendering
 * -------------------------------------------
 * - Rutas principales (login, register, dashboard) se prerenderizan.
 * - Las rutas protegidas (con lazy-loading y guards) se renderizan solo en cliente.
 * - Las páginas de error también se prerenderizan.
 */

export const serverRoutes: ServerRoute[] = [
  // 🔹 Rutas públicas
  { path: '', renderMode: RenderMode.Prerender },
  { path: 'login', renderMode: RenderMode.Prerender },
  { path: 'register', renderMode: RenderMode.Prerender },
  { path: 'u/:handle', renderMode: RenderMode.Server },

  // 🔹 Dashboard (solo estructura general prerenderizable)
  { path: 'dashboard', renderMode: RenderMode.Prerender },

  // 🔹 Lazy features (solo cliente)
  { path: 'profile/**', renderMode: RenderMode.Client },
  { path: 'coaching/**', renderMode: RenderMode.Client },
  { path: 'cursos/**', renderMode: RenderMode.Client },
  { path: 'entrenamiento/**', renderMode: RenderMode.Client },
  { path: 'actividad/**', renderMode: RenderMode.Client },
  { path: 'evaluation/**', renderMode: RenderMode.Client },
  { path: 'curriculum/**', renderMode: RenderMode.Client },
  { path: 'gamification/**', renderMode: RenderMode.Client },
  { path: 'challenges/**', renderMode: RenderMode.Client },
  { path: 'notifications/**', renderMode: RenderMode.Client },
  { path: 'certificates/**', renderMode: RenderMode.Client },

  // 🔹 Páginas de error
  { path: 'forbidden', renderMode: RenderMode.Prerender },
  { path: 'not-found', renderMode: RenderMode.Prerender },

  // 🔹 Fallback global
  { path: '**', renderMode: RenderMode.Prerender },
];
