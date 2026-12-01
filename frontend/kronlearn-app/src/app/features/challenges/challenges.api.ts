import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { Observable } from 'rxjs';

export interface ChallengeDto {
  id?: string;
  from_user_ref?: string;
  to_user_ref: string;
  module_id: string | null;
  status?: 'sent' | 'accepted' | 'rejected' | 'completed';
  payload?: { message?: string; [key: string]: any };
  created_at?: string;
}

@Injectable({ providedIn: 'root' })
export class ChallengesApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);

  /** Listar retos del usuario autenticado */
  mine(): Observable<ChallengeDto[]> {
    return this.http.get<ChallengeDto[]>(`${this.endpoints.challenges}/api/v1/challenges/me`);
  }

  /** Listar usuarios disponibles para desafiar */
  available(): Observable<any> {
    return this.http.get(`${this.endpoints.challenges}/api/v1/challenges/available`);
  }

  /** Enviar un reto */
  send(dto: ChallengeDto): Observable<ChallengeDto> {
    return this.http.post<ChallengeDto>(`${this.endpoints.challenges}/api/v1/challenges/send`, dto);
  }

  /** Actualizar el estado de un reto */
  updateStatus(id: string, status: ChallengeDto['status']): Observable<ChallengeDto> {
    return this.http.patch<ChallengeDto>(
      `${this.endpoints.challenges}/api/v1/challenges/${id}/status`,
      { status }
    );
  }
}
