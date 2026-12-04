import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { DebateAnswer, DebateQuestion } from './models';

@Injectable({ providedIn: 'root' })
export class DiscusionApi {
  private readonly http = inject(HttpClient);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly BASE = `${this.services.evaluation}/api/v1/forum`;

  async getCurrentQuestion(topic?: string): Promise<DebateQuestion> {
    let params = new HttpParams();
    if (topic) params = params.set('topic', topic);
    return await firstValueFrom(
      this.http.get<DebateQuestion>(`${this.BASE}/current`, { params })
    );
  }

  async postAnswer(content: string, topic?: string): Promise<DebateAnswer> {
    const body: { content: string; topic?: string } = { content };
    if (topic) body.topic = topic;
    return await firstValueFrom(
      this.http.post<DebateAnswer>(`${this.BASE}/current/answer`, body)
    );
  }
}
