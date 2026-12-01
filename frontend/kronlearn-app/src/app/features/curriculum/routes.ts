import { Routes } from '@angular/router';

export const CURRICULUM_ROUTES: Routes = [
  { path: '', redirectTo: 'approve-level', pathMatch: 'full' },
  {
    path: 'approve-level',
    loadComponent: () =>
      import('./approve-level/approve-level.page').then((m) => m.ApproveLevelPage),
  },
  {
    path: 'generate-route',
    loadComponent: () =>
      import('./generate-route/generate-route.page').then((m) => m.GenerateRoutePage),
  },
];
