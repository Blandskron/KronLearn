import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { environment } from '../../../environments/environment';
import { ENV_SERVICES } from '../config/environment.token';
import { tokenStore } from '../auth/token.store';

function isTrustedApiUrl(url: string, allowedPrefixes: string[]): boolean {
  if (url.startsWith('/api/')) {
    return true;
  }
  return allowedPrefixes.some((prefix) => prefix && url.startsWith(prefix));
}

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const services = inject(ENV_SERVICES, { optional: true }) ?? environment.services;
  const allowedPrefixes = Object.values(services).filter((v): v is string => typeof v === 'string' && v.length > 0);

  if (!isTrustedApiUrl(req.url, allowedPrefixes)) {
    return next(req);
  }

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
