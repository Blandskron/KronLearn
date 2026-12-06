import { Routes } from '@angular/router';
import { ListPage } from './list/list.page';
import { PreguntasPage } from './preguntas/preguntas.page';

/**
 * Un solo recorrido (auditoría learning-paths, Ciclo 4): lista → workspace del curso → cuestionario, con el
 * resultado en pantalla. Las vistas antiguas de niveles y de resultado se retiraron; sus rutas redirigen.
 */
export const CURSOS_ROUTES: Routes = [
  { path: '', redirectTo: 'list', pathMatch: 'full' },
  { path: 'list', component: ListPage, title: 'Mis cursos' },
  { path: 'catalogo', loadComponent: () => import('./catalogo/catalogo.page').then(m => m.CatalogoPage), title: 'Catálogo de cursos' },
  { path: ':id/workspace', loadComponent: () => import('./workspace/workspace.page').then(m => m.CourseWorkspacePage), title: 'Curso' },
  { path: ':id/niveles', redirectTo: ':id/workspace', pathMatch: 'full' },
  { path: 'niveles/:id/preguntas', component: PreguntasPage, title: 'Evaluación de la lección' },
  { path: 'niveles/:id/resultado', redirectTo: 'list', pathMatch: 'full' },
];
