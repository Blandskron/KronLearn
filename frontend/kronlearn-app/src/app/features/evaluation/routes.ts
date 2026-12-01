// src/app/features/evaluation/routes.ts
import { Routes } from '@angular/router';

export const EVALUATION_ROUTES: Routes = [
  { path: '', redirectTo: 'evaluate', pathMatch: 'full' },

  {
    path: 'evaluate',
    loadComponent: () =>
      import('./evaluate/evaluate.page').then(m => m.EvaluatePage),
    title: 'Evaluar con EVALUATION',
    data: { breadcrumb: 'Evaluar' }
  },
  {
    path: 'generate-level',
    loadComponent: () =>
      import('./generate-level/generate-level.page').then(m => m.GenerateLevelPage),
    title: 'Generar Nivel',
    data: { breadcrumb: 'Generar Nivel' }
  }
];
