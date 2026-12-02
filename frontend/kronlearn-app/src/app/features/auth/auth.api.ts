import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { Observable } from 'rxjs';
import {
  LoginDto,
  RegisterDto,
  LoginResponse,
  RegisterResponse,
  MeResponse,
  RefreshResponse,
  LogoutResponse,
} from './models';

@Injectable({ providedIn: 'root' })
export class AuthApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);

  login(dto: LoginDto): Observable<LoginResponse> {
    return this.http.post<LoginResponse>(`${this.endpoints.auth}/auth/login/`, dto);
  }

  logout(): Observable<LogoutResponse> {
    return this.http.post<LogoutResponse>(`${this.endpoints.auth}/auth/logout/`, {});
  }

  me(): Observable<MeResponse> {
    return this.http.get<MeResponse>(`${this.endpoints.auth}/auth/me/`);
  }

  refresh(token: string): Observable<RefreshResponse> {
    return this.http.post<RefreshResponse>(
      `${this.endpoints.auth}/auth/refresh/`,
      { refresh: token }
    );
  }

  register(dto: RegisterDto): Observable<RegisterResponse> {
    return this.http.post<RegisterResponse>(`${this.endpoints.auth}/auth/register/`, dto);
  }
}
