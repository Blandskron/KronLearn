import { HttpInterceptorFn } from '@angular/common/http';
import { tokenStore } from '../auth/token.store';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const token = tokenStore().accessToken();
  const cloned = token
    ? req.clone({
        withCredentials: true,
        setHeaders: {
          Authorization: `Bearer ${token}`,
        },
      })
    : req.clone({ withCredentials: true });

  return next(cloned);
};
