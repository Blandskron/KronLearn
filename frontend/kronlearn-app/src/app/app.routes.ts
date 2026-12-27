// src/app/app.routes.ts
import { Routes } from '@angular/router';
import { AuthGuard } from './core/auth/auth.guard';
import { AdminGuard } from './core/auth/admin.guard';
import { AuthorGuard } from './core/auth/author.guard';
import { GuestGuard } from './core/auth/guest.guard';
import { LayoutComponent } from './core/layout/layout.component';

export const routes: Routes = [
  { path: '', loadComponent: () => import('./features/landing/landing.page').then(m => m.LandingPage), pathMatch: 'full' },
  { path: 'login', canActivate: [GuestGuard], loadComponent: () => import('./features/auth/login/login.page').then(m => m.LoginPage) },
  { path: 'auth/callback', loadComponent: () => import('./features/auth/callback/auth-callback.page').then(m => m.AuthCallbackPage) },
  { path: 'register', canActivate: [GuestGuard], loadComponent: () => import('./features/auth/register/register.page').then(m => m.RegisterPage) },
  { path: 'forgot-password', canActivate: [GuestGuard], loadComponent: () => import('./features/auth/reset/forgot-password.page').then(m => m.ForgotPasswordPage) },
  { path: 'reset-password', canActivate: [GuestGuard], loadComponent: () => import('./features/auth/reset/reset-password.page').then(m => m.ResetPasswordPage) },
  { path: 'verify', loadComponent: () => import('./features/public-verify/public-verify.page').then(m => m.PublicVerifyPage) },
  { path: 'verify/:code', loadComponent: () => import('./features/public-verify/public-verify.page').then(m => m.PublicVerifyPage) },
  { path: 'u/:handle', loadComponent: () => import('./features/portfolio/public-portfolio.page').then(m => m.PublicPortfolioPage) },

  // Autenticado
  {
    path: '',
    component: LayoutComponent,
    canActivate: [AuthGuard],
    children: [
      { path: 'dashboard', loadComponent: () => import('./dashboard/dashboard.page').then(m => m.DashboardPage) },
      { path: 'mis-certificaciones', loadComponent: () => import('./features/mis-certificaciones/mis-certificaciones.page').then(m => m.MisCertificacionesPage) },
      { path: 'profile', loadChildren: () => import('./features/profile/routes').then(m => m.PROFILE_ROUTES) },
      { path: 'coaching', loadChildren: () => import('./features/coaching/routes').then(m => m.COACHING_ROUTES) },
      { path: 'cursos', loadChildren: () => import('./features/cursos/routes').then(m => m.CURSOS_ROUTES) },
      { path: 'courses', redirectTo: 'cursos/list', pathMatch: 'full' },
      { path: 'entrenamiento', loadChildren: () => import('./features/entrenamiento/routes').then(m => m.ENTRENAMIENTO_ROUTES) },
      { path: 'practice', redirectTo: 'entrenamiento/list', pathMatch: 'full' },
      { path: 'discusion', loadChildren: () => import('./features/discusion/routes').then(m => m.DISCUSION_ROUTES),},
      { path: 'evaluation', loadChildren: () => import('./features/evaluation/routes').then(m => m.EVALUATION_ROUTES) },
      { path: 'curriculum', canActivate: [AdminGuard], loadChildren: () => import('./features/curriculum/routes').then(m => m.CURRICULUM_ROUTES) },
      { path: 'autoria', canActivate: [AuthorGuard], loadChildren: () => import('./features/autoria/routes').then(m => m.AUTORIA_ROUTES) },
      { path: 'admin', canActivate: [AdminGuard], loadComponent: () => import('./features/admin/admin-console.page').then(m => m.AdminConsolePage) },
      { path: 'actividad', loadChildren: () => import('./features/actividad/routes').then(m => m.ACTIVIDAD_ROUTES) },
      { path: 'gamification', loadChildren: () => import('./features/gamification/routes').then(m => m.GAMIFICATION_ROUTES) },
      { path: 'challenges', loadChildren: () => import('./features/challenges/routes').then(m => m.CHALLENGES_ROUTES) },
      { path: 'notifications', loadChildren: () => import('./features/notifications/routes').then(m => m.NOTIFICATIONS_ROUTES) },
      { path: 'certificates', loadChildren: () => import('./features/certificates/routes').then(m => m.CERTIFICATES_ROUTES) },
      { path: 'settings/privacy', loadComponent: () => import('./features/settings/privacy-settings.page').then(m => m.SettingsPrivacyPage) },
      { path: 'settings', redirectTo: 'settings/privacy', pathMatch: 'full' },
    ]
  },

  // Errores
  { path: 'forbidden', loadComponent: () => import('./features/errors/forbidden.page').then(m => m.ForbiddenPage) },
  { path: 'not-found', loadComponent: () => import('./features/errors/not-found.page').then(m => m.NotFoundPage) },


  {
    path: '**',
    loadComponent: () => import('./features/errors/not-found.page').then(m => m.NotFoundPage),
  }

];
