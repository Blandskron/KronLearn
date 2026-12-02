import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { InitResponse, AnswersPayload, FeedbackResponse, Profile } from './models';
import { tokenStore } from '../../core/auth/token.store';

@Injectable({ providedIn: 'root' })
export class ProfileApi {
  private http = inject(HttpClient);
  private tokens = tokenStore();
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly BASE = `${this.services.profile}/api/v1`;

  private headers(): HttpHeaders {
    const token = this.tokens.accessToken();
    let headers = new HttpHeaders({
      'Content-Type': 'application/json',
      Accept: 'application/json',
    });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  init(
    user_ref: string,
    age: number,
    country: string,
    target_topic = 'Aprendizaje General',
    prior_knowledge_level = 'beginner',
    pace = 'moderate',
    language = 'es'
  ): Observable<InitResponse> {
    return this.http.post<InitResponse>(
      `${this.BASE}/profile/init`,
      { user_ref, age, country, target_topic, prior_knowledge_level, pace, language },
      { headers: this.headers() }
    );
  }

  submitAnswers(payload: AnswersPayload): Observable<FeedbackResponse> {
    return this.http.post<FeedbackResponse>(
      `${this.BASE}/profile/answers`,
      payload,
      { headers: this.headers() }
    );
  }

  getMyProfile(): Observable<Profile> {
    return this.http.get<Profile>(`${this.BASE}/profile/me`, {
      headers: this.headers(),
    });
  }

  getProfile(id: number): Observable<FeedbackResponse> {
    return this.http.get<FeedbackResponse>(`${this.BASE}/profile/${id}`, {
      headers: this.headers(),
    });
  }
}
