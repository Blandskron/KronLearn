import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders, HttpParams } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { tokenStore } from '../../core/auth/token.store';
import { SafeStorageService } from '../../core/platform/safe-storage.service';

export interface Palabra {
  id?: string;
  competencia: string;
  palabra: string;
  significado: string;
}

export interface Competencia {
  competencia: string;
  palabras: Palabra[];
}

export interface ServerFlashcard {
  term_id: string;
  topic: string;
  term: string;
  definition: string;
  repetitions: number;
  interval_days: number;
  ease_factor: number;
  next_review_at: string;
  is_due: boolean;
}

@Injectable({ providedIn: 'root' })
export class EntrenamientoApi {
  private readonly http = inject(HttpClient);
  private readonly storage = inject(SafeStorageService);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly BASE = `${this.services.activities}/api/v1/glossary`;

  private headers(): HttpHeaders {
    const token = tokenStore().accessToken() || this.storage.getLocal('token');
    let headers = new HttpHeaders({
      'Content-Type': 'application/json',
      Accept: 'application/json',
    });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  async getCompetencias(search?: string): Promise<Competencia[]> {
    let params = new HttpParams();
    if (search?.trim()) params = params.set('search', search.trim());
    return firstValueFrom(
      this.http.get<Competencia[]>(`${this.BASE}/tree`, {
        headers: this.headers(),
        params,
      })
    );
  }

  async getPalabrasPorCompetencia(competencia: string): Promise<Competencia> {
    return firstValueFrom(
      this.http.get<Competencia>(
        `${this.BASE}/${encodeURIComponent(competencia)}`,
        { headers: this.headers() }
      )
    );
  }

  async getFlashcards(dueOnly = false, topic?: string): Promise<ServerFlashcard[]> {
    let params = new HttpParams().set('due_only', String(dueOnly));
    if (topic?.trim()) params = params.set('topic', topic.trim());
    return firstValueFrom(
      this.http.get<ServerFlashcard[]>(`${this.BASE}/flashcards/due`, {
        headers: this.headers(),
        params,
      })
    );
  }

  async reviewFlashcard(termId: string, quality: 1 | 3 | 5): Promise<ServerFlashcard> {
    return firstValueFrom(
      this.http.post<ServerFlashcard>(
        `${this.BASE}/flashcards/${encodeURIComponent(termId)}/review`,
        { quality },
        { headers: this.headers() }
      )
    );
  }
}
