// src/app/features/evaluation/evaluation.api.ts
import { inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { Observable } from 'rxjs';

export interface EvaluationEvaluationDto {
  user_ref: string;
  module_id: string;
  user_response: string;
}

export interface EvaluationGenerateLevelDto {
  user_ref: string;
}

export class EvaluationApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);

  evaluate(dto: EvaluationEvaluationDto): Observable<any> {
    return this.http.post(`${this.endpoints.evaluation}/api/v1/evaluation/evaluate`, dto);
  }

  evaluateRubric(payload: any): Observable<any> {
    return this.http.post(`${this.endpoints.evaluation}/api/v1/evaluation/evaluate-rubric`, payload);
  }

  getMyEvaluations(): Observable<any[]> {
    return this.http.get<any[]>(`${this.endpoints.evaluation}/api/v1/evaluation/evaluations/me`);
  }

  generateLevel(dto: EvaluationGenerateLevelDto): Observable<any> {
    return this.http.post(`${this.endpoints.evaluation}/api/v1/evaluation/generate-level`, dto);
  }

  getAiTransparency(): Observable<{ ai_generated: boolean; disclosure: string; human_review_available: boolean }> {
    return this.http.get<{ ai_generated: boolean; disclosure: string; human_review_available: boolean }>(
      `${this.endpoints.evaluation}/api/v1/evaluation/ai-transparency`
    );
  }

  requestHumanReview(evaluationId: string, reason: string): Observable<{ status: string; evaluation_id: string }> {
    return this.http.post<{ status: string; evaluation_id: string }>(
      `${this.endpoints.evaluation}/api/v1/evaluation/appeal`,
      { evaluation_id: evaluationId, reason },
      { withCredentials: true }
    );
  }
}
