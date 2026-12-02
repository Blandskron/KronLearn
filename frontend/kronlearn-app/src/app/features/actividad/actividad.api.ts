import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { tokenStore } from '../../core/auth/token.store';

export interface Training {
  id: string | number;
  topic?: string;
  title: string;
  question: string;
  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
  correct_option?: string;
}

export interface TrainingAnswerResult {
  training_id: string;
  correct: boolean;
  correct_option: string;
}

@Injectable({ providedIn: 'root' })
export class ActividadApi {
  private http = inject(HttpClient);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly BASE = `${this.services.training}/api/v1/training`;

  private headers(): HttpHeaders {
    const token =
      tokenStore().accessToken() ||
      (typeof window !== 'undefined' ? localStorage.getItem('token') : null);
    let headers = new HttpHeaders({
      'Content-Type': 'application/json',
      Accept: 'application/json',
    });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  async getAll(): Promise<Training[]> {
    return await firstValueFrom(
      this.http.get<Training[]>(`${this.BASE}/`, { headers: this.headers(), withCredentials: true })
    );
  }

  async checkAnswer(trainingId: string | number, selectedOption: string): Promise<TrainingAnswerResult> {
    return await firstValueFrom(
      this.http.post<TrainingAnswerResult>(
        `${this.BASE}/${trainingId}/answer`,
        { selected_option: selectedOption.toUpperCase() },
        { headers: this.headers(), withCredentials: true }
      )
    );
  }
}
