import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { Observable } from 'rxjs';
import {
  ChangePasswordDto,
  ChangePasswordResponse,
  DetailResponse,
  LoginDto,
  LoginResponse,
  LogoutResponse,
  MeResponse,
  PasswordResetConfirmDto,
  PasswordResetRequestDto,
  RefreshResponse,
  RegisterDto,
  RegisterResponse,
  UpdateProfileDto,
} from './models';

@Injectable({ providedIn: 'root' })
export class AuthApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);

  login(dto: LoginDto): Observable<LoginResponse> {
    // withCredentials: el navegador debe guardar la cookie HttpOnly de refresh que emite el login.
    return this.http.post<LoginResponse>(`${this.endpoints.auth}/auth/login/`, dto, { withCredentials: true });
  }

  /** Revoca la sesión de la cookie HttpOnly; el refresh token nunca pasa por JavaScript. */
  logout(): Observable<LogoutResponse> {
    return this.http.post<LogoutResponse>(`${this.endpoints.auth}/auth/logout/`, {}, {
      withCredentials: true,
    });
  }

  me(): Observable<MeResponse> {
    return this.http.get<MeResponse>(`${this.endpoints.auth}/auth/me/`, {
      withCredentials: true,
    });
  }

  /** Renueva el access token con la cookie HttpOnly de refresh. */
  refresh(): Observable<RefreshResponse> {
    return this.http.post<RefreshResponse>(`${this.endpoints.auth}/auth/refresh/`, {}, {
      withCredentials: true,
    });
  }

  register(dto: RegisterDto): Observable<RegisterResponse> {
    return this.http.post<RegisterResponse>(`${this.endpoints.auth}/auth/register/`, dto);
  }

  updateProfile(dto: UpdateProfileDto): Observable<MeResponse> {
    return this.http.patch<MeResponse>(`${this.endpoints.auth}/auth/me/`, dto, {
      withCredentials: true,
    });
  }

  changePassword(dto: ChangePasswordDto): Observable<ChangePasswordResponse> {
    return this.http.post<ChangePasswordResponse>(`${this.endpoints.auth}/auth/password/change/`, dto, {
      withCredentials: true,
    });
  }

  requestPasswordReset(dto: PasswordResetRequestDto): Observable<DetailResponse> {
    return this.http.post<DetailResponse>(`${this.endpoints.auth}/auth/password/reset/`, dto);
  }

  confirmPasswordReset(dto: PasswordResetConfirmDto): Observable<DetailResponse> {
    return this.http.post<DetailResponse>(`${this.endpoints.auth}/auth/password/reset/confirm/`, dto);
  }
}
