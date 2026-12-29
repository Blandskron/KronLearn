import { HttpContextToken, HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, switchMap, throwError } from 'rxjs';
import { AuthService } from '../auth/auth.service';
import { tokenStore } from '../auth/token.store';
import { StorageUtil } from '../../utils/storage';
import { UserStore } from '../state/user.store';

export const RETRIED_AFTER_REFRESH = new HttpContextToken<boolean>(() => false);

function isPublicRoute(url: string): boolean {
  return (
    url === '/' ||
    url.startsWith('/login') ||
    url.startsWith('/register') ||
    url.startsWith('/auth/callback') ||
    url.startsWith('/verify') ||
    url.startsWith('/u/')
  );
}

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const router = inject(Router);
  const userStore = inject(UserStore);
  const authService = inject(AuthService);

  return next(req).pipe(
    catchError((err: HttpErrorResponse) => {
      const isAuthEndpoint =
        req.url.includes('/oauth/token') ||
        req.url.includes('/oauth/authorize') ||
        req.url.includes('/.well-known/openid-configuration') ||
        req.url.includes('/kroniam-config.json');

      const alreadyRetried = req.context.get(RETRIED_AFTER_REFRESH);

      const unauth =
        err.status === 401 ||
        (err.status === 403 &&
          typeof err.error?.detail === 'string' &&
          err.error.detail.toLowerCase().includes('not authenticated'));

      if (unauth && !isAuthEndpoint && !alreadyRetried) {
        if (!tokenStore().accessToken() && isPublicRoute(router.url)) {
          return throwError(() => err);
        }

        return authService.refresh().pipe(
          switchMap((resp) => {
            const retried = req.clone({
              withCredentials: true,
              context: req.context.set(RETRIED_AFTER_REFRESH, true),
              setHeaders: { Authorization: `Bearer ${resp.access}` },
            });
            return next(retried);
          }),
          catchError((refreshErr) => {
            console.warn('🔒 Sesión inválida → limpiando y redirigiendo a /login');
            tokenStore().clear();
            userStore.clear();
            StorageUtil.clearSession();
            StorageUtil.clearLocal();
            if (!isPublicRoute(router.url)) {
              router.navigateByUrl('/login?reason=expired');
            }
            return throwError(() => refreshErr);
          })
        );
      } else if (err.status === 403 && !isAuthEndpoint) {
        if (req.method === 'GET') {
          router.navigateByUrl('/forbidden');
        }
      } else if (err.status === 404) {
        if (!req.url.includes('/profile/me')) {
          console.info('ℹ️ Recurso no encontrado (404):', req.url);
        }
      } else {
        console.error('HTTP error:', err);
      }

      return throwError(() => err);
    })
  );
};
