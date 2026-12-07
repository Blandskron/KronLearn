import { ApplicationConfig, ErrorHandler, importProvidersFrom, inject, provideAppInitializer } from '@angular/core';
import { provideRouter, withComponentInputBinding, withInMemoryScrolling } from '@angular/router';
import { routes } from '../../app.routes';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { authInterceptor } from '../http/auth.interceptor';
import { errorInterceptor } from '../http/error.interceptor';
import { apiPrefixInterceptor } from '../http/api-prefix.interceptor';
import { GlobalErrorHandler } from '../error/global-error.handler';
import { ThemeService } from '../../design-system';
import { registerLocaleData } from '@angular/common';
import localeEs from '@angular/common/locales/es';

// Los pipes que formatean en español (`date:'mediumDate':'':'es'`) necesitan los datos del locale;
// sin ellos Angular lanza NG02100 y la vista no se renderiza.
registerLocaleData(localeEs);

export const appConfig: ApplicationConfig = {
  providers: [
    { provide: ErrorHandler, useClass: GlobalErrorHandler },
    provideAppInitializer(() => {
      inject(ThemeService);
    }),
    provideRouter(routes, withComponentInputBinding(), withInMemoryScrolling({ anchorScrolling: 'enabled' })),
    provideHttpClient(withInterceptors([apiPrefixInterceptor, authInterceptor, errorInterceptor])),
    importProvidersFrom()
  ]
};
