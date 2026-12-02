import { Routes } from '@angular/router';
import { ListPage } from './list/list.page';
import { DetailPage } from './detail/detail.page';

export const ENTRENAMIENTO_ROUTES: Routes = [
  { path: '', redirectTo: 'list', pathMatch: 'full' },
  { path: 'list', component: ListPage },
  { path: 'flashcards', loadComponent: () => import('./flashcards/flashcards.page').then(m => m.FlashcardsPage) },
  { path: ':competencia', component: DetailPage },
];
