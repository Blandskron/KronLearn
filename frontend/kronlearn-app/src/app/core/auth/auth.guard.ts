// src/app/core/auth/auth.guard.ts
import { CanActivateFn, Router, UrlTree } from '@angular/router';
import { inject } from '@angular/core';
import { tokenStore } from './token.store';
import { StorageUtil } from '../../utils/storage';
import { UserStore } from '../state/user.store';

/**
 * AuthGuard
 * ----------
 * Redirige al login si no hay token válido.
 * Limpia sesión automáticamente en caso de pérdida o token inválido.
 */
export const AuthGuard: CanActivateFn = (): boolean | UrlTree => {
  const router = inject(Router);
  const store = tokenStore();
  const userStore = inject(UserStore);

  const token = store.accessToken();
  const valid = !!token && token !== 'null' && token.trim() !== '';

  if (!valid) {
    store.clear();
    userStore.clear();
    StorageUtil.clearSession();
    StorageUtil.clearLocal();
    return router.parseUrl('/login');
  }

  return true;
};
