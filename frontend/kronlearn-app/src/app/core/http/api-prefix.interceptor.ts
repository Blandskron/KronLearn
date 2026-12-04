import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { API_GATEWAY_PREFIX } from '../config/environment.token';

function generateTraceId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `kl-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
}

export const apiPrefixInterceptor: HttpInterceptorFn = (req, next) => {
  const prefix = inject(API_GATEWAY_PREFIX);
  const needsPrefix = Boolean(prefix && prefix.length && !req.url.startsWith('http'));
  const url = needsPrefix ? `${prefix}${req.url.startsWith('/') ? '' : '/'}${req.url}` : req.url;

  const setHeaders: Record<string, string> = {};
  if (!req.headers.has('X-Trace-ID')) {
    setHeaders['X-Trace-ID'] = generateTraceId();
  }

  return next(req.clone({ url, setHeaders }));
};
