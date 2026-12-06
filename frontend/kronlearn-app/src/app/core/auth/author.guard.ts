import { inject } from '@angular/core';
import { CanActivateFn, Router, UrlTree } from '@angular/router';
import { UserStore } from '../state/user.store';

/** Autoría del catálogo: instructores y administradores. learning-paths vuelve a comprobar el rol. */
export const AuthorGuard: CanActivateFn = (): boolean | UrlTree => {
  const router = inject(Router);
  return inject(UserStore).isAuthor() ? true : router.parseUrl('/forbidden');
};
