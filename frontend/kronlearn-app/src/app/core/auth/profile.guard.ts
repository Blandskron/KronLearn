// src/app/core/auth/profile.guard.ts
import { CanActivateFn, Router } from '@angular/router';
import { inject } from '@angular/core';
import { ProfileApi } from '../../features/profile/profile.api';
import { of } from 'rxjs';
import { catchError, map } from 'rxjs/operators';

/**
 * ProfileGuard
 * -------------
 * Si el perfil existe -> redirige a dashboard
 * Si no existe (404) -> permite pasar al flujo de creación (init)
 * No verifica token: eso ya lo garantiza AuthGuard en el árbol de rutas.
 */
export const ProfileGuard: CanActivateFn = () => {
  const router = inject(Router);
  const api = inject(ProfileApi); // providedIn: 'root'

  return api.getMyProfile().pipe(
    map(profile => {
      if (profile && profile.id && profile.segment) {
        console.log('🟢 Perfil existente detectado, redirigiendo a dashboard.');
        return router.parseUrl('/dashboard');
      }
      console.warn('⚠️ Perfil incompleto → se permite continuar a Init');
      return true;
    }),
    catchError(err => {
      if (err?.status === 404 || err?.error?.detail === 'Perfil no encontrado') {
        console.warn('🧠 Perfil no encontrado → se permite entrar a Init');
        return of(true); // ✅ deja pasar a /profile/init
      }
      console.error('❌ Error inesperado al verificar perfil:', err);
      return of(true); // ⚠️ fallback: nunca bloquea Init
    })
  );
};
