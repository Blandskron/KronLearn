import { Routes } from '@angular/router';

export const NOTIFICATIONS_ROUTES: Routes = [
  { path: '', redirectTo: 'inbox', pathMatch: 'full' },
  {
    path: 'inbox',
    title: 'Notificaciones · KronLearn',
    loadComponent: () => import('./inbox/inbox.page').then((m) => m.InboxPage),
  },
  // La antigua pantalla "Marcar todas" vive ahora como acción de la bandeja y de la campana.
  { path: 'mark-all', redirectTo: 'inbox', pathMatch: 'full' },
];
