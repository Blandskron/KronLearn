import { Routes } from '@angular/router';

export const NOTIFICATIONS_ROUTES: Routes = [
  { path: '', redirectTo: 'inbox', pathMatch: 'full' },
  {
    path: 'inbox',
    loadComponent: () =>
      import('./inbox/inbox.page').then((m) => m.InboxPage),
  },
  {
    path: 'mark-all',
    loadComponent: () =>
      import('./mark-all/mark-all.page').then((m) => m.MarkAllPage),
  },
];
