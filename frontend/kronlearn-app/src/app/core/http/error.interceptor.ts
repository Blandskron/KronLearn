import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { tokenStore } from '../auth/token.store';
import { StorageUtil } from '../../utils/storage';
import { UserStore } from '../state/user.store';

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const router = inject(Router);
  const userStore = inject(UserStore);

  return next(req).pipe(
    catchError((err: HttpErrorResponse) => {
      // 🚫 No redirigir si el error viene del endpoint de login
      const isLoginEndpoint = req.url.includes('/auth/login');

      const unauth =
        err.status === 401 ||
        (err.status === 403 &&
          typeof err.error?.detail === 'string' &&
          err.error.detail.toLowerCase().includes('not authenticated'));

      if (unauth && !isLoginEndpoint) {
        console.warn('🔒 Sesión inválida → limpiando y redirigiendo a /login');
        tokenStore().clear();
        userStore.clear();
        StorageUtil.clearSession();
        StorageUtil.clearLocal();
        router.navigateByUrl('/login');
      } else if (err.status === 403 && !isLoginEndpoint) {
        router.navigateByUrl('/forbidden');
      } else if (err.status === 404) {
        console.info('ℹ️ Recurso no encontrado (404):', req.url);
      } else {
        console.error('HTTP error:', err);
      }

      return throwError(() => err);
    })
  );
};
