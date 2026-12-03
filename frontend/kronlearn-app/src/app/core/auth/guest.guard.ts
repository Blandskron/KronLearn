import { isPlatformBrowser } from '@angular/common';
import { inject, PLATFORM_ID } from '@angular/core';
import { CanActivateFn, Router, UrlTree } from '@angular/router';
import { tokenStore } from './token.store';

/**
 * GuestGuard
 * ----------
 * Evita que usuarios con sesión activa en memoria accedan a /login o /register,
 * redirigiéndolos al dashboard sin destruir su sesión.
 */
export const GuestGuard: CanActivateFn = (): boolean | UrlTree => {
  const router = inject(Router);
  const platformId = inject(PLATFORM_ID);

  if (!isPlatformBrowser(platformId)) {
    return true;
  }

  const token = tokenStore().accessToken();
  if (token && token !== 'null' && token.trim() !== '') {
    return router.parseUrl('/dashboard');
  }

  return true;
};
