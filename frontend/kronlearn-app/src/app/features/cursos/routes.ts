import { Routes } from '@angular/router';
import { ListPage } from './list/list.page';
import { NivelesPage } from './niveles/niveles.page';
import { PreguntasPage } from './preguntas/preguntas.page';
import { ResultadoPage } from './resultado/resultado.page';

export const CURSOS_ROUTES: Routes = [
  { path: '', redirectTo: 'list', pathMatch: 'full' },
  { path: 'list', component: ListPage },
  { path: ':id/niveles', component: NivelesPage },
  { path: ':id/workspace', loadComponent: () => import('./workspace/workspace.page').then(m => m.CourseWorkspacePage) },
  { path: 'niveles/:id/preguntas', component: PreguntasPage },
  { path: 'niveles/:id/resultado', component: ResultadoPage },
];
