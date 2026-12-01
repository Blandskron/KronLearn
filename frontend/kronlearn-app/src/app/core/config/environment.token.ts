import { InjectionToken } from '@angular/core';
import { environment } from '../../../environments/environment';

export type ServicesMap = typeof environment.services;

export const ENV_SERVICES = new InjectionToken<ServicesMap>('ENV_SERVICES', {
  providedIn: 'root',
  factory: () => environment.services
});

export const API_GATEWAY_PREFIX = new InjectionToken<string>('API_GATEWAY_PREFIX', {
  providedIn: 'root',
  factory: () => environment.apiGatewayPrefix
});
