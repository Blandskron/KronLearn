import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';

export interface EvaluateRubricRequest {
  course_id?: string;
  module_id?: string;
  level_id?: string;
  topic?: string;
  submission_text: string;
}

export interface CriterionScoreOut {
  criterion_id: string;
  criterion_name: string;
  score: number;
  achieved_level: string;
  justification: string;
}

export interface EvaluationSignalResponse {
  evaluation_id: string;
  trace_id?: string | null;
  user_ref: string;
  course_id: string;
  module_id: string;
  level_id: string;
  rubric_id: string;
  overall_score: number;
  objective_met: boolean;
  criterion_scores: CriterionScoreOut[];
  strengths: string[];
  knowledge_gaps: string[];
  personalized_feedback: string;
  evaluated_at: string;
}

export interface GenerateLevelRequest {
  topic: string;
  learning_objectives: string[];
  prior_knowledge_level?: 'none' | 'beginner' | 'intermediate' | 'advanced';
  question_count?: number;
}

export interface GeneratedQuestionOut {
  question: string;
  options: string[];
  correct_index: number;
  explanation: string;
}

export interface GenerateLevelResponse {
  topic: string;
  questions: GeneratedQuestionOut[];
}

export interface AiTransparencyNotice {
  ai_generated: boolean;
  disclosure: string;
  human_review_available: boolean;
  appeal_endpoint?: string;
}

export interface AppealResponse {
  appeal_id: string;
  status: string;
  evaluation_id: string;
  user_ref: string;
  reason: string;
}

export interface AppealRecordOut {
  id: string;
  evaluation_id: string;
  user_ref: string;
  reason: string;
  status: string;
  reviewer_ref?: string | null;
  resolution_note?: string | null;
  resolved_at?: string | null;
  created_at: string;
}

export interface AppealResolvePayload {
  status: 'approved' | 'rejected' | 'resolved';
  resolution_note?: string | null;
}

export interface PeerReviewRequest {
  evaluation_id: string;
  clarity_score: number;
  depth_score: number;
  feedback: string;
}

export interface PeerReviewOut {
  id: string;
  evaluation_id: string;
  reviewer_ref: string;
  clarity_score: number;
  depth_score: number;
  overall_score: number;
  feedback: string;
  created_at: string;
}

export interface CompetencyAnalyticsResponse {
  evaluations_count: number;
  average_score: number;
  retention_risk: 'low' | 'medium' | 'high' | 'unknown';
  competencies: Array<{
    name: string;
    average_score: number;
    samples: number;
  }>;
}

@Injectable({ providedIn: 'root' })
export class EvaluationApi {
  private readonly http = inject(HttpClient);
  private readonly endpoints = inject(ENV_SERVICES);

  evaluate(payload: EvaluateRubricRequest): Observable<EvaluationSignalResponse> {
    return this.http.post<EvaluationSignalResponse>(
      `${this.endpoints.evaluation}/api/v1/evaluation/evaluate`,
      payload
    );
  }

  evaluateRubric(payload: EvaluateRubricRequest): Observable<EvaluationSignalResponse> {
    return this.http.post<EvaluationSignalResponse>(
      `${this.endpoints.evaluation}/api/v1/evaluation/evaluate-rubric`,
      payload
    );
  }

  getMyEvaluations(limit = 20, offset = 0): Observable<EvaluationSignalResponse[]> {
    const params = new HttpParams().set('limit', limit).set('offset', offset);
    return this.http.get<EvaluationSignalResponse[]>(
      `${this.endpoints.evaluation}/api/v1/evaluation/evaluations/me`,
      { params }
    );
  }

  generateLevel(dto: GenerateLevelRequest): Observable<GenerateLevelResponse> {
    return this.http.post<GenerateLevelResponse>(
      `${this.endpoints.evaluation}/api/v1/evaluation/generate-level`,
      dto
    );
  }

  getAiTransparency(): Observable<AiTransparencyNotice> {
    return this.http.get<AiTransparencyNotice>(
      `${this.endpoints.evaluation}/api/v1/evaluation/ai-transparency`
    );
  }

  requestHumanReview(evaluationId: string, reason: string): Observable<AppealResponse> {
    return this.http.post<AppealResponse>(
      `${this.endpoints.evaluation}/api/v1/evaluation/appeal`,
      { evaluation_id: evaluationId, reason },
      { withCredentials: true }
    );
  }

  getCompetencyAnalytics(): Observable<CompetencyAnalyticsResponse> {
    return this.http.get<CompetencyAnalyticsResponse>(
      `${this.endpoints.evaluation}/api/v1/evaluation/analytics/competencies`
    );
  }

  getEvaluationById(evaluationId: string): Observable<EvaluationSignalResponse> {
    return this.http.get<EvaluationSignalResponse>(
      `${this.endpoints.evaluation}/api/v1/evaluation/evaluations/${encodeURIComponent(evaluationId)}`
    );
  }

  getAppeals(filters?: { status?: string; userRef?: string; limit?: number; offset?: number }): Observable<AppealRecordOut[]> {
    let params = new HttpParams();
    if (filters?.status) params = params.set('status', filters.status);
    if (filters?.userRef) params = params.set('user_ref', filters.userRef);
    if (filters?.limit !== undefined) params = params.set('limit', filters.limit);
    if (filters?.offset !== undefined) params = params.set('offset', filters.offset);
    return this.http.get<AppealRecordOut[]>(
      `${this.endpoints.evaluation}/api/v1/evaluation/appeals`,
      { params }
    );
  }

  resolveAppeal(appealId: string, payload: AppealResolvePayload): Observable<AppealRecordOut> {
    return this.http.patch<AppealRecordOut>(
      `${this.endpoints.evaluation}/api/v1/evaluation/appeals/${encodeURIComponent(appealId)}`,
      payload
    );
  }

  submitPeerReview(payload: PeerReviewRequest): Observable<{ peer_review_id: string; status: string; overall_score: number }> {
    return this.http.post<{ peer_review_id: string; status: string; overall_score: number }>(
      `${this.endpoints.evaluation}/api/v1/evaluation/peer-review`,
      payload
    );
  }

  getPeerReviews(evaluationId?: string): Observable<PeerReviewOut[]> {
    let params = new HttpParams();
    if (evaluationId) params = params.set('evaluation_id', evaluationId);
    return this.http.get<PeerReviewOut[]>(
      `${this.endpoints.evaluation}/api/v1/evaluation/peer-reviews`,
      { params }
    );
  }
}
