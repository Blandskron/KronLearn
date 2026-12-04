import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';

export interface Training {
  id: string;
  topic?: string;
  title: string;
  question: string;
  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
  active?: boolean;
  created_at?: string;
  correct_option?: string;
}

export interface TrainingAnswerResult {
  training_id: string;
  correct: boolean;
  correct_option: string;
}

@Injectable({ providedIn: 'root' })
export class ActividadApi {
  private readonly http = inject(HttpClient);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly BASE = `${this.services.training}/api/v1/training`;

  async getAll(options?: { topic?: string; limit?: number; offset?: number }): Promise<Training[]> {
    let params = new HttpParams();
    if (options?.topic) params = params.set('topic', options.topic);
    if (options?.limit !== undefined) params = params.set('limit', options.limit);
    if (options?.offset !== undefined) params = params.set('offset', options.offset);
    return await firstValueFrom(
      this.http.get<Training[]>(`${this.BASE}/`, { params })
    );
  }

  async getRandom(topic?: string): Promise<Training> {
    let params = new HttpParams();
    if (topic) params = params.set('topic', topic);
    return await firstValueFrom(
      this.http.get<Training>(`${this.BASE}/random`, { params })
    );
  }

  async checkAnswer(trainingId: string | number, selectedOption: string): Promise<TrainingAnswerResult> {
    return await firstValueFrom(
      this.http.post<TrainingAnswerResult>(
        `${this.BASE}/${encodeURIComponent(String(trainingId))}/answer`,
        { selected_option: selectedOption.toUpperCase() }
      )
    );
  }
}
