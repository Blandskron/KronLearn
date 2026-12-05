import { inject, Injectable } from '@angular/core';
import { Router } from '@angular/router';
import { finalize, Observable, shareReplay, tap } from 'rxjs';
import { AuthApi } from '../../features/auth/auth.api';
import {
  ChangePasswordDto,
  ChangePasswordResponse,
  LoginDto,
  LoginResponse,
  LogoutResponse,
  MeResponse,
  PasswordResetConfirmDto,
  PasswordResetRequestDto,
  RefreshResponse,
  RegisterDto,
  UpdateProfileDto,
} from '../../features/auth/models';
import { StorageUtil } from '../../utils/storage';
import { ProfileStore } from '../../features/profile/profile.store';
import { UserStore } from '../state/user.store';
import { tokenStore } from './token.store';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly store = tokenStore();
  private readonly userStore = inject(UserStore);
  private readonly profileStore = inject(ProfileStore);
  private readonly api = inject(AuthApi);
  private readonly router = inject(Router);
  private refreshInFlight$: Observable<RefreshResponse> | null = null;

  login(dto: LoginDto) {
    return this.api.login(dto).pipe(
      tap((resp: LoginResponse) => {
        this.store.set({
          accessToken: resp.access_token,
          refreshToken: resp.refresh_token,
        });
        this.userStore.setUser(resp.user);
      })
    );
  }

  register(dto: RegisterDto) {
    return this.api.register(dto);
  }

  me() {
    return this.api.me().pipe(
      tap((resp: MeResponse) => {
        this.userStore.setUser(resp);
      })
    );
  }

  updateProfile(dto: UpdateProfileDto) {
    return this.api.updateProfile(dto).pipe(
      tap((resp: MeResponse) => {
        this.userStore.setUser(resp);
      })
    );
  }

  changePassword(dto: ChangePasswordDto) {
    return this.api.changePassword(dto).pipe(
      tap((resp: ChangePasswordResponse) => {
        this.store.set({
          accessToken: resp.access_token,
          refreshToken: resp.refresh_token,
        });
      })
    );
  }

  requestPasswordReset(dto: PasswordResetRequestDto) {
    return this.api.requestPasswordReset(dto);
  }

  confirmPasswordReset(dto: PasswordResetConfirmDto) {
    return this.api.confirmPasswordReset(dto);
  }

  refresh(): Observable<RefreshResponse> {
    if (this.refreshInFlight$) {
      return this.refreshInFlight$;
    }

    const currentRefresh = this.store.refreshToken();
    this.refreshInFlight$ = this.api.refresh(currentRefresh).pipe(
      tap((resp: RefreshResponse) => {
        this.store.set({
          accessToken: resp.access,
          refreshToken: resp.refresh ?? currentRefresh,
        });
      }),
      finalize(() => {
        this.refreshInFlight$ = null;
      }),
      shareReplay(1)
    );

    return this.refreshInFlight$;
  }

  logout() {
    const currentRefresh = this.store.refreshToken();
    return this.api.logout(currentRefresh).pipe(
      tap((_resp: LogoutResponse) => {
        this.clearSession();
        this.router.navigateByUrl('/login');
      }),
      // Si la API falla igual se limpia el estado
      tap({
        error: () => {
          this.clearSession();
          this.router.navigateByUrl('/login');
        },
      })
    );
  }

  /** Limpia completamente la sesión local */
  clearSession() {
    this.store.clear();
    this.userStore.clear();
    this.profileStore.clear();
    StorageUtil.clearSession();
    StorageUtil.clearLocal();
  }
}
