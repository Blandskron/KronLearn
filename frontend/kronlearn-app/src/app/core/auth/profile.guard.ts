import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { ProfileStore } from '../../features/profile/profile.store';

/**
 * Protege /profile/init: si el perfil ya está diagnosticado lleva al dashboard y, si falta responder el
 * diagnóstico, lo retoma. Sin perfil (o si el servicio falla) deja entrar al formulario.
 * La regla "perfil completo" vive solo en ProfileStore.
 */
export const ProfileGuard: CanActivateFn = async (_route, state) => {
  const router = inject(Router);
  const store = inject(ProfileStore);
  await store.load(true);
  if (store.isDiagnosed() && !state.url.includes('restart=true')) return router.parseUrl('/dashboard');
  if (store.needsDiagnostic()) return router.parseUrl('/profile/detect');
  return true;
};
