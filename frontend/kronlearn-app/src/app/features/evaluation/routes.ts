// src/app/features/evaluation/routes.ts
import { Routes } from '@angular/router';

export const EVALUATION_ROUTES: Routes = [
  { path: '', redirectTo: 'evaluate', pathMatch: 'full' },

  {
    path: 'evaluate',
    loadComponent: () =>
      import('./evaluate/evaluate.page').then(m => m.EvaluatePage),
    title: 'Evaluación Formativa',
    data: { breadcrumb: 'Evaluar' }
  },
  // Las preguntas de cada nivel se escriben al materializar el curso (learning-paths, Ciclo 3):
  // la antigua página suelta "Generar Nivel" se retiró y su enlace lleva a Mis cursos.
  { path: 'generate-level', redirectTo: '/cursos/list', pathMatch: 'full' }
];
