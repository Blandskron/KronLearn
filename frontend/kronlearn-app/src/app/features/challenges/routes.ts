import { Routes } from '@angular/router';

export const CHALLENGES_ROUTES: Routes = [
  { path: '', redirectTo: 'me', pathMatch: 'full' },
  {
    path: 'me',
    loadComponent: () =>
      import('./my-challenges/my-challenges.page').then((m) => m.MyChallengesPage),
  },
  {
    path: 'send',
    loadComponent: () =>
      import('./send/send.page').then((m) => m.SendChallengePage),
  },
  {
    path: 'update-status',
    loadComponent: () =>
      import('./update-status/update-status.page').then((m) => m.UpdateChallengeStatusPage),
  },
];
