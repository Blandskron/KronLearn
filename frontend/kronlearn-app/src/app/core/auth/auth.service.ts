import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ENV_SERVICES } from '../config/environment.token';
import { tokenStore } from './token.store';
import { UserStore } from '../state/user.store';
import {
  LoginDto,
  RegisterDto,
  LoginResponse,
  RegisterResponse,
  MeResponse,
  RefreshResponse,
  LogoutResponse,
} from '../../features/auth/models';
import { AuthApi } from '../../features/auth/auth.api';
import { tap } from 'rxjs';
import { Router } from '@angular/router';
import { StorageUtil } from '../../utils/storage';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);
  private store = tokenStore();
  private userStore = inject(UserStore);
  private api = inject(AuthApi);
  private router = inject(Router);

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
    return this.api.register(dto).pipe(
      tap((resp: RegisterResponse) => {
        this.userStore.setUser({
          id: resp.id,
          username: resp.username,
          email: resp.email,
          is_active: resp.is_active,
          groups: resp.groups,
        });
      })
    );
  }

  me() {
    return this.api.me().pipe(
      tap((resp: MeResponse) => {
        this.userStore.setUser(resp);
      })
    );
  }

  refresh() {
    const refresh = this.store.refreshToken();
    if (!refresh) return this.api.refresh('');
    return this.api.refresh(refresh).pipe(
      tap((resp: RefreshResponse) => {
        this.store.set({
          accessToken: resp.access,
          refreshToken: resp.refresh,
        });
      })
    );
  }

  logout() {
    return this.api.logout().pipe(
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
  private clearSession() {
    this.store.clear();
    this.userStore.clear();
    StorageUtil.clearSession();
    StorageUtil.clearLocal();
  }
}
