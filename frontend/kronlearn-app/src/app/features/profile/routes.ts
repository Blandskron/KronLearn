import { Routes } from '@angular/router';
import { InitPage } from './init/init.page';
import { DetectPage } from './detect/detect.page';
import { FinalizePage } from './finalize/finalize.page';
import { ProfileGuard } from '../../core/auth/profile.guard';

export const PROFILE_ROUTES: Routes = [
  {
    path: 'init',
    canActivate: [ProfileGuard],
    component: InitPage,
  },
  { path: 'detect', component: DetectPage },
  { path: 'finalize', component: FinalizePage },
];
