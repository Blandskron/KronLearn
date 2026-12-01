import { HttpInterceptorFn } from '@angular/common/http';
import { tokenStore } from '../auth/token.store';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const token = tokenStore().accessToken();
  if (!token) return next(req);

  const cloned = req.clone({
    setHeaders: {
      Authorization: `Bearer ${token}`,
    },
  });

  return next(cloned);
};
