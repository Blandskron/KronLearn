import { inject, Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import {
  AvailableChallengesOut,
  ChallengeDuelScoreOut,
  ChallengeOut,
  ChallengeRoleFilter,
  ChallengeScoreSubmitIn,
  ChallengeSendIn,
  ChallengeStatus,
  WeeklyLeagueEntryOut,
} from './models';

export type {
  AvailableChallengesOut,
  ChallengeDuelScoreOut,
  ChallengeOut,
  ChallengeRoleFilter,
  ChallengeScoreSubmitIn,
  ChallengeSendIn,
  ChallengeStatus,
  WeeklyLeagueEntryOut,
} from './models';

@Injectable({ providedIn: 'root' })
export class ChallengesApi {
  private readonly http = inject(HttpClient);
  private readonly endpoints = inject(ENV_SERVICES);

  /** Listar retos del usuario autenticado con paginación y filtros opcionales */
  mine(options?: {
    limit?: number;
    offset?: number;
    status?: ChallengeStatus;
    role?: ChallengeRoleFilter;
  }): Observable<ChallengeOut[]> {
    let params = new HttpParams();
    if (options?.limit != null) params = params.set('limit', String(options.limit));
    if (options?.offset != null) params = params.set('offset', String(options.offset));
    if (options?.status) params = params.set('status', options.status);
    if (options?.role && options.role !== 'all') params = params.set('role', options.role);

    return this.http.get<ChallengeOut[]>(`${this.endpoints.challenges}/api/v1/challenges/me`, {
      params,
    });
  }

  /** Obtener tema principal y cursos disponibles del estudiante para proponer retos */
  available(): Observable<AvailableChallengesOut> {
    return this.http.get<AvailableChallengesOut>(
      `${this.endpoints.challenges}/api/v1/challenges/available`
    );
  }

  /** Enviar un nuevo reto entre pares */
  send(dto: ChallengeSendIn): Observable<ChallengeOut> {
    return this.http.post<ChallengeOut>(`${this.endpoints.challenges}/api/v1/challenges/send`, dto);
  }

  /** Actualizar el estado de un reto */
  updateStatus(id: string, status: ChallengeStatus): Observable<ChallengeOut> {
    const safeId = encodeURIComponent(id.trim());
    return this.http.patch<ChallengeOut>(
      `${this.endpoints.challenges}/api/v1/challenges/${safeId}/status`,
      { status }
    );
  }

  /** Enviar puntaje de duelo 1v1 */
  submitScore(id: string, payload: ChallengeScoreSubmitIn): Observable<ChallengeDuelScoreOut> {
    const safeId = encodeURIComponent(id.trim());
    return this.http.post<ChallengeDuelScoreOut>(
      `${this.endpoints.challenges}/api/v1/challenges/${safeId}/submit-score`,
      payload
    );
  }

  /** Obtener tabla de posiciones anonimizada de la liga semanal (últimos 7 días) */
  weeklyLeague(limit = 20): Observable<WeeklyLeagueEntryOut[]> {
    const params = new HttpParams().set('limit', String(limit));
    return this.http.get<WeeklyLeagueEntryOut[]>(
      `${this.endpoints.challenges}/api/v1/challenges/leagues/weekly`,
      { params }
    );
  }
}
