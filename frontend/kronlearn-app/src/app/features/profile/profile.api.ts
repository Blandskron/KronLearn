import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import {
  AnswerItem,
  DiagnosticState,
  FeedbackResponse,
  InitResponse,
  LearnerProfile,
  ProfileErrorCode,
  ProfileInitPayload,
  ProfileUpdatePayload,
} from './models';

/** Cliente de learner-profile. La autorización la agrega el interceptor de autenticación. */
@Injectable({ providedIn: 'root' })
export class ProfileApi {
  private readonly http = inject(HttpClient);
  private readonly services = inject(ENV_SERVICES, { optional: true }) ?? environment.services;
  private readonly base = `${this.services.profile}/api/v1/profile`;

  init(payload: ProfileInitPayload, restart = false): Observable<InitResponse> {
    const query = restart ? '?restart=true' : '';
    return this.http.post<InitResponse>(`${this.base}/init${query}`, payload);
  }

  diagnostic(): Observable<DiagnosticState> {
    return this.http.get<DiagnosticState>(`${this.base}/me/diagnostic`);
  }

  submitAnswers(answers: AnswerItem[]): Observable<FeedbackResponse> {
    return this.http.post<FeedbackResponse>(`${this.base}/answers`, { answers });
  }

  getMyProfile(): Observable<LearnerProfile> {
    return this.http.get<LearnerProfile>(`${this.base}/me`);
  }

  update(changes: ProfileUpdatePayload): Observable<LearnerProfile> {
    return this.http.patch<LearnerProfile>(`${this.base}/me`, changes);
  }
}

/** Extrae el código de dominio (`detail.code`) de un error del servicio, si lo hay. */
export function profileErrorCode(err: unknown): ProfileErrorCode | 'rate_limited' | 'unavailable' | null {
  if (!(err instanceof HttpErrorResponse)) return null;
  if (err.status === 429) return 'rate_limited';
  if (err.status === 0 || err.status >= 500) return 'unavailable';
  const detail = (err.error as { detail?: { code?: string } } | null)?.detail;
  return (detail?.code as ProfileErrorCode | undefined) ?? null;
}
