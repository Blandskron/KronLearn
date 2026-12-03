import { inject } from '@angular/core';
import { CanActivateFn, Router, UrlTree } from '@angular/router';
import { UserStore } from '../state/user.store';

export const AdminGuard: CanActivateFn = (): boolean | UrlTree => {
  const router = inject(Router);
  const userStore = inject(UserStore);

  if (!userStore.isAdmin()) {
    return router.parseUrl('/forbidden');
  }

  return true;
};
