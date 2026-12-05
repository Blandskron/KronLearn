// src/app/features/gamification/routes.ts
import { Routes } from '@angular/router';

export const GAMIFICATION_ROUTES: Routes = [
  { path: '', redirectTo: 'points', pathMatch: 'full' },
  {
    path: 'points',
    loadComponent: () => import('./points/points.page').then((m) => m.PointsPage),
    title: 'Mi progreso · KronLearn',
    data: { breadcrumb: 'Mi progreso' },
  },
  {
    path: 'ranking',
    loadComponent: () => import('./ranking/ranking.page').then((m) => m.RankingPage),
    title: 'Leaderboard · KronLearn',
    data: { breadcrumb: 'Leaderboard' },
  },
];
