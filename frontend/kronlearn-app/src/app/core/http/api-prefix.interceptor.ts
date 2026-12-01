import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { API_GATEWAY_PREFIX } from '../config/environment.token';

export const apiPrefixInterceptor: HttpInterceptorFn = (req, next) => {
  const prefix = inject(API_GATEWAY_PREFIX);
  if (!prefix || !prefix.length || req.url.startsWith('http')) {
    return next(req);
  }
  const url = `${prefix}${req.url.startsWith('/') ? '' : '/'}${req.url}`;
  return next(req.clone({ url }));
};
