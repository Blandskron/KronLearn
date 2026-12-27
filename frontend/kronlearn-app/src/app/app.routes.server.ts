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
  { path: 'auth/callback', renderMode: RenderMode.Client },
  { path: 'register', renderMode: RenderMode.Prerender },
  { path: 'forgot-password', renderMode: RenderMode.Prerender },
  { path: 'reset-password', renderMode: RenderMode.Client },
  { path: 'verify', renderMode: RenderMode.Prerender },
  { path: 'verify/:code', renderMode: RenderMode.Client },
  { path: 'u/:handle', renderMode: RenderMode.Server },

  // 🔹 Rutas protegidas (solo cliente)
  { path: 'dashboard', renderMode: RenderMode.Client },
  { path: 'admin', renderMode: RenderMode.Client },
  { path: 'mis-certificaciones', renderMode: RenderMode.Client },
  { path: 'settings/**', renderMode: RenderMode.Client },
  { path: 'discusion/**', renderMode: RenderMode.Client },
  { path: 'profile/**', renderMode: RenderMode.Client },
  { path: 'coaching/**', renderMode: RenderMode.Client },
  { path: 'cursos/**', renderMode: RenderMode.Client },
  { path: 'entrenamiento/**', renderMode: RenderMode.Client },
  { path: 'actividad/**', renderMode: RenderMode.Client },
  { path: 'evaluation/**', renderMode: RenderMode.Client },
  { path: 'curriculum/**', renderMode: RenderMode.Client },
  { path: 'autoria/**', renderMode: RenderMode.Client },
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
