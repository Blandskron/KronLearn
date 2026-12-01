import { Routes } from '@angular/router';
import { ActividadListPage } from './list/list.page';
import { ActividadPlayPage } from './play/play.page';

export const ACTIVIDAD_ROUTES: Routes = [
  { path: '', redirectTo: 'list', pathMatch: 'full' },
  { path: 'list', component: ActividadListPage },
  { path: 'play', component: ActividadPlayPage },
];
