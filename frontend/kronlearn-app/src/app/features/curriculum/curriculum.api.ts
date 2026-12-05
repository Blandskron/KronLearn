import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { firstValueFrom, Observable } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';

export interface CurriculumRecommendation {
  id?: string;
  title: string;
  description: string;
  priority: 'high' | 'medium' | 'low';
  duration_minutes?: number;
  match_percentage?: number;
  impact_level?: 'Alto' | 'Medio' | 'Bajo';
  competencia?: string;
  resource_id?: number | string;
  resource_type?: 'curso' | 'level' | 'actividad' | 'activity';
}

export interface RecommendedPathResponse {
  user_id: string;
  recommendations: CurriculumRecommendation[];
  learning_path?: CourseBlueprint | null;
  insights?: string[];
}

export type ApproveLevelDecision = 'approved' | 'rejected' | 'needs_revision';

export interface ApproveLevelRequest {
  user_ref: string;
  decision: ApproveLevelDecision;
  reviewer_note?: string | null;
  title?: string;
  description?: string;
}

export interface ApproveLevelResponse {
  level_id: string;
  decision: ApproveLevelDecision;
  next_level_triggered: boolean;
  ai_summary: string;
  suggestions: string[];
}

export interface CurriculumReviewOut {
  id: string;
  level_id: string;
  user_ref: string;
  decision: ApproveLevelDecision;
  reviewer_note?: string | null;
  ai_feedback: Record<string, unknown>;
  created_at: string;
}

export interface GenerateRouteRequest {
  topic: string;
  learning_goals: string[];
  prior_knowledge_level: 'none' | 'beginner' | 'intermediate' | 'advanced';
  pace: 'relaxed' | 'moderate' | 'intensive';
  language: string;
}

export interface LearnerProfile {
  profile_id?: string;
  user_ref: string;
  target_topic: string;
  learning_goals: string[];
  prior_knowledge_level: 'none' | 'beginner' | 'intermediate' | 'advanced';
  pace: 'relaxed' | 'moderate' | 'intensive';
  language: string;
  preferred_modalities?: string[];
  trace_id?: string | null;
}

export interface EvaluationAndAdaptationSignal {
  user_ref: string;
  course_id: string;
  module_id: string;
  level_id: string;
  rubric_id: string;
  overall_score: number;
  objective_met: boolean;
  criterion_scores: Array<{
    criterion_id: string;
    criterion_name: string;
    score: number;
    achieved_level: string;
    justification: string;
  }>;
  strengths?: string[];
  knowledge_gaps?: string[];
  personalized_feedback: string;
  adaptations?: Array<{
    action: 'none' | 'remedial_content' | 'accelerate' | 'change_modality' | 'suggest_break' | 'adjust_pace';
    reason: string;
    target_agent?: 'profiling_engine' | 'curriculum_engine' | 'both';
    suggested_focus_topics?: string[];
  }>;
}

export interface RecalibrationRequest {
  learner_profile: LearnerProfile;
  evaluation_signal: EvaluationAndAdaptationSignal;
}

export interface CourseLevelSpec {
  level_id?: string;
  order: number;
  title: string;
  learning_objectives: string[];
  activities: Array<Record<string, unknown>>;
  rubric: Record<string, unknown>;
}

export interface CourseModuleSpec {
  module_id?: string;
  order: number;
  title: string;
  description: string;
  levels: CourseLevelSpec[];
}

export interface CourseBlueprint {
  course_id: string;
  trace_id?: string | null;
  user_ref: string;
  topic: string;
  title: string;
  description: string;
  target_profile_id: string;
  learning_outcomes: string[];
  modules: CourseModuleSpec[];
  glossary_terms?: Record<string, string>;
}

export interface QuickTraining {
  id: string;
  topic: string;
  title: string;
  question: string;
  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
  active: boolean;
  created_at: string;
}

export interface QuickTrainingCreate {
  topic: string;
  title: string;
  question: string;
  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
  correct_option: 'A' | 'B' | 'C' | 'D';
}

export type QuickTrainingUpdate = Partial<QuickTrainingCreate> & { active?: boolean };

@Injectable({ providedIn: 'root' })
export class CurriculumApi {
  private readonly http = inject(HttpClient);
  private readonly endpoints = inject(ENV_SERVICES);

  approveLevel(levelId: string, payload: ApproveLevelRequest): Observable<ApproveLevelResponse> {
    return this.http.patch<ApproveLevelResponse>(
      `${this.endpoints.curriculum}/api/v1/curriculum/levels/${encodeURIComponent(levelId)}/approve`,
      payload
    );
  }

  generateRoute(payload: GenerateRouteRequest): Observable<CourseBlueprint> {
    return this.http.post<CourseBlueprint>(
      `${this.endpoints.curriculum}/api/v1/curriculum/routes/generate`,
      payload
    );
  }

  /** Diseña un curso con el perfil que guarda learner-profile (el servidor no acepta uno del cliente). */
  designCourse(): Observable<CourseBlueprint> {
    return this.http.post<CourseBlueprint>(`${this.endpoints.curriculum}/api/v1/curriculum/courses/design`, {});
  }

  recalibrateCourse(payload: RecalibrationRequest): Observable<CourseBlueprint> {
    return this.http.post<CourseBlueprint>(
      `${this.endpoints.curriculum}/api/v1/curriculum/courses/recalibrate`,
      payload
    );
  }

  getMyCourses(limit = 20, offset = 0): Observable<CourseBlueprint[]> {
    const params = new HttpParams().set('limit', limit).set('offset', offset);
    return this.http.get<CourseBlueprint[]>(
      `${this.endpoints.curriculum}/api/v1/curriculum/courses/me`,
      { params }
    );
  }

  getCourseById(courseId: string): Observable<CourseBlueprint> {
    return this.http.get<CourseBlueprint>(
      `${this.endpoints.curriculum}/api/v1/curriculum/courses/${encodeURIComponent(courseId)}`
    );
  }

  deleteCourse(courseId: string): Observable<void> {
    return this.http.delete<void>(
      `${this.endpoints.curriculum}/api/v1/curriculum/courses/${encodeURIComponent(courseId)}`
    );
  }

  getReviews(filters?: { levelId?: string; userRef?: string; limit?: number; offset?: number }): Observable<CurriculumReviewOut[]> {
    let params = new HttpParams();
    if (filters?.levelId) params = params.set('level_id', filters.levelId);
    if (filters?.userRef) params = params.set('user_ref', filters.userRef);
    if (filters?.limit !== undefined) params = params.set('limit', filters.limit);
    if (filters?.offset !== undefined) params = params.set('offset', filters.offset);
    return this.http.get<CurriculumReviewOut[]>(
      `${this.endpoints.curriculum}/api/v1/curriculum/reviews`,
      { params }
    );
  }

  createTraining(payload: QuickTrainingCreate): Observable<QuickTraining> {
    return this.http.post<QuickTraining>(
      `${this.endpoints.curriculum}/api/v1/training/`,
      payload
    );
  }

  updateTraining(trainingId: string, payload: QuickTrainingUpdate): Observable<QuickTraining> {
    return this.http.patch<QuickTraining>(
      `${this.endpoints.curriculum}/api/v1/training/${encodeURIComponent(trainingId)}`,
      payload
    );
  }

  deactivateTraining(trainingId: string): Observable<void> {
    return this.http.delete<void>(
      `${this.endpoints.curriculum}/api/v1/training/${encodeURIComponent(trainingId)}`
    );
  }

  getRandomTraining(topic?: string): Observable<QuickTraining> {
    let params = new HttpParams();
    if (topic) params = params.set('topic', topic);
    return this.http.get<QuickTraining>(
      `${this.endpoints.curriculum}/api/v1/training/random`,
      { params }
    );
  }

  /** Obtiene prácticas recomendadas activas para un usuario */
  async getRecommendedPath(userId: string): Promise<RecommendedPathResponse> {
    try {
      const trainings = await firstValueFrom(
        this.http.get<QuickTraining[]>(
          `${this.endpoints.curriculum}/api/v1/training/`
        )
      );

      const recommendations: CurriculumRecommendation[] = trainings.map((t, index) => ({
        id: String(t.id),
        title: t.title,
        description: t.question,
        priority: index < 3 ? 'high' : index < 6 ? 'medium' : 'low',
        impact_level: index < 3 ? 'Alto' : 'Medio',
        competencia: t.topic || 'Práctica Adaptativa',
      }));

      return {
        user_id: userId,
        recommendations,
        learning_path: null,
        insights: [],
      };
    } catch (error) {
      console.error('Error al obtener prácticas recomendadas:', error);
      throw error;
    }
  }

  /** Obtiene ejercicios de práctica rápida disponibles */
  async getQuickTrainings(topic?: string, limit = 20, offset = 0): Promise<QuickTraining[]> {
    let params = new HttpParams().set('limit', limit).set('offset', offset);
    if (topic) params = params.set('topic', topic);
    return firstValueFrom(
      this.http.get<QuickTraining[]>(`${this.endpoints.curriculum}/api/v1/training/`, { params })
    );
  }
}
