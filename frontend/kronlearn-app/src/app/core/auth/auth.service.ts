import { inject, Injectable } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, finalize, from, map, Observable, of, shareReplay } from 'rxjs';
import {
  LogoutResponse,
  MeResponse,
  RefreshResponse,
} from '../../features/auth/models';
import { ProfileStore } from '../../features/profile/profile.store';
import { StorageUtil } from '../../utils/storage';
import { UserStore } from '../state/user.store';
import { KroniamService } from './kroniam.service';
import { tokenStore } from './token.store';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly store = tokenStore();
  private readonly userStore = inject(UserStore);
  private readonly profileStore = inject(ProfileStore);
  private readonly kroniam = inject(KroniamService);
  private readonly router = inject(Router);
  private refreshInFlight$: Observable<RefreshResponse> | null = null;

  /** Redirige al endpoint de salida de KronIAM (separado para pruebas). */
  protected redirectExternal(url: string): void {
    window.location.assign(url);
  }

  /** Inicia el flujo OIDC Authorization Code + PKCE S256 contra KronIAM. */
  loginWithKroniam(returnUrl?: string): Promise<void> {
    return this.kroniam.startLogin({ returnUrl });
  }

  /** Inicia el registro en KronIAM con prompt=create (si está habilitado). */
  registerWithKroniam(returnUrl?: string): Promise<void> {
    return this.kroniam.startLogin({ prompt: 'create', returnUrl });
  }

  /** Indica si la pestaña tenía una sesión KronIAM activa antes de recargar (F5). */
  hasActiveSession(): boolean {
    return this.kroniam.hasActiveSessionMarker();
  }

  /** Intenta restaurar la sesión tras F5 con prompt=none sobre la sesión SSO de KronIAM. */
  trySilentRestore(returnUrl?: string): Promise<void> {
    return this.kroniam.startLogin({ prompt: 'none', returnUrl });
  }

  supportsRegistration(): Promise<boolean> {
    return this.kroniam.supportsPromptCreate();
  }

  me(): Observable<MeResponse> {
    const current = this.userStore.user();
    if (!current) {
      throw new Error('No hay sesión activa.');
    }
    return of(current);
  }

  refresh(): Observable<RefreshResponse> {
    if (this.refreshInFlight$) {
      return this.refreshInFlight$;
    }

    this.refreshInFlight$ = from(this.kroniam.refreshTokens()).pipe(
      finalize(() => {
        this.refreshInFlight$ = null;
      }),
      shareReplay(1)
    );

    return this.refreshInFlight$;
  }

  logout(): Observable<LogoutResponse> {
    return from(this.kroniam.buildLogoutUrl()).pipe(
      map((logoutUrl) => {
        this.clearSession();
        if (logoutUrl) {
          this.redirectExternal(logoutUrl);
        } else {
          void this.router.navigateByUrl('/login');
        }
        return { message: 'Sesión cerrada.' };
      }),
      catchError(() => {
        this.clearSession();
        void this.router.navigateByUrl('/login');
        return of({ message: 'Sesión cerrada localmente.' });
      }),
      shareReplay(1)
    );
  }

  /** Limpia completamente la sesión local en memoria y storage */
  clearSession(): void {
    this.store.clear();
    this.userStore.clear();
    this.profileStore.clear();
    this.kroniam.clearSessionMarker();
    StorageUtil.clearSession();
    StorageUtil.clearLocal();
  }
}
