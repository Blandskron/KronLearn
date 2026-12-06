import { Routes } from '@angular/router';

/** Autoría del catálogo (auditoría learning-paths, Ciclo 5). Protegida con AuthorGuard en app.routes. */
export const AUTORIA_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./autoria-list.page').then(m => m.AutoriaListPage), title: 'Autoría de cursos' },
  { path: 'revisiones', loadComponent: () => import('./revisiones.page').then(m => m.RevisionesPage), title: 'Revisiones de certificados' },
  { path: ':id', loadComponent: () => import('./editor/course-editor.page').then(m => m.CourseEditorPage), title: 'Editar curso' },
];
