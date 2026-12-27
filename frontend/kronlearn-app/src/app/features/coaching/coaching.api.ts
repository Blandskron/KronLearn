import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { tokenStore } from '../../core/auth/token.store';
import { firstValueFrom, Observable } from 'rxjs';

export interface ChatInitRequest {
  name: string;
}

export interface ChatContinueRequest {
  name: string;
  text: string;
}

export interface ChatResponse {
  reply: string;
  emotional_state: string;
  key_points: string[];
  last_interaction_at: string;
}

export interface FatiguePayload {
  user_ref?: string;
  language?: string;
  text?: string;
  signals?: {
    activity_markers?: string[];
    time_elapsed_secs?: number;
  };
}

export interface FatigueResponse {
  suggest_break: boolean;
  coaching_snippet: string;
  break_seconds?: number;
}

@Injectable({ providedIn: 'root' })
export class CoachingApi {
  private http = inject(HttpClient);

  private readonly services = inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly BASE = `${this.services.coaching}/api/v1/chat`;

  private getToken(): string | null {
    return tokenStore().accessToken();
  }

  private headers(): HttpHeaders {
    const token = this.getToken();
    let headers = new HttpHeaders({
      'Content-Type': 'application/json',
      Accept: 'application/json',
    });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  init(name: string): Promise<ChatResponse> {
    return firstValueFrom(
      this.http.post<ChatResponse>(
        `${this.BASE}/init`,
        { name },
        { headers: this.headers() }
      )
    );
  }

  continue(name: string, text: string): Promise<ChatResponse> {
    return firstValueFrom(
      this.http.post<ChatResponse>(
        `${this.BASE}/continue`,
        { name, message: text, text },
        { headers: this.headers() }
      )
    );
  }

  fatigue(payload?: FatiguePayload): Observable<FatigueResponse> {
    const text =
      payload?.text ??
      'recomiéndame tomarme un descanso detectaste que estoy fatigada';
    return this.http.post<FatigueResponse>(
      `${this.BASE}/continue`,
      { name: 'Usuario', text },
      { headers: this.headers() }
    );
  }
}
