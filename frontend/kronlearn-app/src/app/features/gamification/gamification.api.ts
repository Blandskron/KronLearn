// src/app/features/gamification/gamification.api.ts
import { inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';

export interface RankingEntry {
  user_ref: string;
  points: number;
  position: number;
  isMe?: boolean;
  avatar?: string;
  name?: string;
}

export interface MyPoints {
  user_ref: string;
  total_points: number;
}

/** DTO ajustado exactamente al backend */
export interface AddPointsDto {
  user_ref: string;
  points: number;
  source: string;
  ref_id?: string | null;
}

export class GamificationApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);

  /** Consultar puntos acumulados del usuario autenticado */
  points() {
    return this.http.get<MyPoints>(
      `${this.endpoints.gamification}/api/v1/gamification/points/me`
    );
  }

  /** Consultar ranking global (solo administradores) */
  getRanking() {
    return this.http.get<RankingEntry[]>(
      `${this.endpoints.gamification}/api/v1/gamification/ranking/admin`
    );
  }

  add(user_ref: string, points: number, source = 'module_completed', ref_id?: string) {
    const payload: AddPointsDto = {
      user_ref,
      points,
      source,
      ref_id: ref_id ?? null,
    };

    return this.http.post(
      `${this.endpoints.gamification}/api/v1/gamification/points/add`,
      payload
    );
  }
}
