// src/app/features/gamification/gamification.api.ts
import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { map } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';

/**
 * Contratos de gamification-service (espejo de kronlearn_shared.contracts.gamification).
 * La unidad visible para el estudiante es "XP" en toda la interfaz.
 */

/** Respuesta de GET /ranking y GET /ranking/me. Los empates comparten `rank`. */
export interface RankingEntryDto {
  rank: number;
  handle: string;
  total_points: number;
  is_me: boolean;
  /** Solo en /ranking/me: el usuario eligió no aparecer para los demás. */
  hidden?: boolean;
}

/** Modelo de vista del ranking: el handle es seudonimizado, nunca el user_ref interno. */
export interface RankingEntry {
  position: number;
  handle: string;
  points: number;
  isMe: boolean;
  /** Tu fila no la ven los demás (elegiste no aparecer). */
  hidden: boolean;
}

export interface Tier {
  level: number;
  code: string;
  name: string;
  min_points: number;
}

/** GET /points/me (PointsBalanceContract): saldo con rango y avance al siguiente. */
export interface PointsBalance {
  user_ref: string;
  total_points: number;
  tier: Tier;
  next_tier: Tier | null;
  points_to_next_tier: number | null;
  /** Avance dentro del rango actual, de 0 a 1. */
  tier_progress: number;
}

export interface Badge {
  code: string;
  kind: 'tier';
  title: string;
  level: number;
  required_points: number;
  unlocked: boolean;
  awarded_at: string | null;
}

/** GET /badges/me (BadgesContract). */
export interface Badges {
  user_ref: string;
  total_points: number;
  items: Badge[];
}

/** GET/PUT /preferences/me (GamificationPreferencesContract). */
export interface GamificationPreferences {
  show_in_leaderboard: boolean;
}

export type PointsSource =
  | 'level_passed'
  | 'course_completed'
  | 'duel_result'
  | 'activity_completed'
  | 'admin_adjustment'
  | 'migration'
  | 'consolidated'
  | 'other';

/** Movimiento del historial (PointsTransactionContract). */
export interface PointsTransaction {
  id: string;
  delta: number;
  balance_after: number;
  source: PointsSource | string;
  source_ref: string | null;
  reason: string;
  created_at: string;
}

export interface PointsHistory {
  items: PointsTransaction[];
  next_offset: number | null;
}

/** GET /streak/me. */
export interface StreakStatus {
  user_ref: string;
  current_streak: number;
  longest_streak: number;
  freeze_available: number;
  timezone: string;
  last_study_date: string | null;
  studied_today: boolean;
  at_risk: boolean;
  /** Últimos 30 días con estudio, en formato ISO (AAAA-MM-DD). */
  active_dates: string[];
}

/** Contrato de POST /api/v1/gamification/points/add (solo administradores, queda auditado en el ledger). */
export interface AdminPointsAdjustmentDto {
  target_user_ref: string;
  /** Distinto de 0; el backend aplica el límite ADMIN_ADJUSTMENT_LIMIT. */
  points: number;
  /** Motivo obligatorio (3 a 255 caracteres). */
  reason: string;
  /** Evita aplicar dos veces el mismo ajuste si se reenvía la petición. */
  idempotency_key?: string;
}

/** Zona horaria IANA del navegador; el servidor la adopta para contar los días de racha. */
export function browserTimeZone(): string | null {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || null;
  } catch {
    return null;
  }
}

function toRankingEntry(row: RankingEntryDto): RankingEntry {
  return { position: row.rank, handle: row.handle, points: row.total_points, isMe: row.is_me, hidden: !!row.hidden };
}

@Injectable({ providedIn: 'root' })
export class GamificationApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);

  private url(path: string): string {
    return `${this.endpoints.gamification}/api/v1/gamification${path}`;
  }

  /** Saldo, rango y avance del usuario autenticado. */
  balance() {
    return this.http.get<PointsBalance>(this.url('/points/me'));
  }

  /** Historial de movimientos, del más reciente al más antiguo. */
  history(limit = 20, offset = 0) {
    return this.http.get<PointsHistory>(this.url('/points/me/history'), { params: { limit, offset } });
  }

  /** Catálogo de insignias con las obtenidas por el usuario. */
  badges() {
    return this.http.get<Badges>(this.url('/badges/me'));
  }

  /** Racha vigente. Envía la zona horaria del navegador para que el servidor cuente bien los días. */
  streak() {
    const zone = browserTimeZone();
    const headers = zone ? new HttpHeaders({ 'X-Timezone': zone }) : undefined;
    return this.http.get<StreakStatus>(this.url('/streak/me'), { headers });
  }

  /** Ranking público paginado (cualquier usuario autenticado), con identificadores seudonimizados. */
  getRanking(limit = 20, offset = 0) {
    return this.http
      .get<RankingEntryDto[]>(this.url('/ranking'), { params: { limit, offset } })
      .pipe(map((rows) => rows.map(toRankingEntry)));
  }

  /** Posición propia, aunque esté fuera de la página visible. */
  myRanking() {
    return this.http.get<RankingEntryDto>(this.url('/ranking/me')).pipe(map(toRankingEntry));
  }

  /** Preferencias de visibilidad (por defecto el usuario aparece en el leaderboard). */
  preferences() {
    return this.http.get<GamificationPreferences>(this.url('/preferences/me'));
  }

  updatePreferences(prefs: GamificationPreferences) {
    return this.http.put<GamificationPreferences>(this.url('/preferences/me'), prefs);
  }

  /** Ajuste administrativo de puntos (el backend exige rol admin) */
  adjustPoints(dto: AdminPointsAdjustmentDto) {
    return this.http.post(this.url('/points/add'), dto);
  }
}
