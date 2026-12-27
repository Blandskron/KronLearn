// src/app/core/auth/auth.guard.ts
import { isPlatformBrowser } from '@angular/common';
import { inject, PLATFORM_ID } from '@angular/core';
import { CanActivateFn, Router, UrlTree } from '@angular/router';
import { catchError, map, Observable, of, switchMap } from 'rxjs';
import { StorageUtil } from '../../utils/storage';
import { UserStore } from '../state/user.store';
import { AuthService } from './auth.service';
import { tokenStore } from './token.store';

/**
 * AuthGuard
 * ----------
 * Verifica token opaco en memoria; ante expiración o recarga (F5):
 * 1) Intenta renovar mediante refresh token rotativo en memoria (`authService.refresh()`).
 * 2) Si la pestaña tenía sesión activa en KronIAM, restaura silenciosamente con `prompt=none`.
 * 3) En caso contrario limpia estado y redirige a `/login`.
 */
export const AuthGuard: CanActivateFn = (
  _route,
  state
): boolean | UrlTree | Observable<boolean | UrlTree> => {
  const router = inject(Router);
  const platformId = inject(PLATFORM_ID);
  const store = tokenStore();
  const userStore = inject(UserStore);
  const authService = inject(AuthService);

  if (!isPlatformBrowser(platformId)) {
    return router.parseUrl('/login');
  }

  const clearAndRedirect = () => {
    store.clear();
    userStore.clear();
    StorageUtil.clearSession();
    StorageUtil.clearLocal();
    return of(router.parseUrl('/login'));
  };

  const token = store.accessToken();
  const valid = !!token && token !== 'null' && token.trim() !== '';
  if (valid) {
    if (userStore.user() || typeof authService.me !== 'function') {
      return true;
    }
    return authService.me().pipe(
      map(() => true),
      catchError(() => clearAndRedirect())
    );
  }

  return authService.refresh().pipe(
    switchMap(() => (typeof authService.me === 'function' ? authService.me() : of(null))),
    map(() => true),
    catchError(() => {
      if (
        typeof authService.hasActiveSession === 'function' &&
        authService.hasActiveSession() &&
        typeof authService.trySilentRestore === 'function'
      ) {
        void authService.trySilentRestore(state?.url || '/dashboard').catch(() => {
          void router.navigateByUrl('/login');
        });
        return of(false);
      }
      return clearAndRedirect();
    })
  );
};
