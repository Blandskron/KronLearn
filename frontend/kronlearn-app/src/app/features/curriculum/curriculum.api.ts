import { inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { firstValueFrom } from 'rxjs';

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
  learning_path?: any;
  insights?: any[];
}

export interface QuickTraining {
  id: number;
  title: string;
  question: string;
  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
  correct_option: string;
}

export class CurriculumApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);

  approveLevel(
    levelId: string,
    decision: 'approved' | 'rejected' | 'changes_requested' = 'approved'
  ) {
    return this.http.patch(
      `${this.endpoints.curriculum}/api/v1/curriculum/levels/${levelId}/approve`,
      { decision }
    );
  }

  generateRoute(payload: any) {
    return this.http.post(
      `${this.endpoints.curriculum}/api/v1/curriculum/routes/generate`,
      payload
    );
  }

  designCourse(learnerProfile: any) {
    return this.http.post(
      `${this.endpoints.curriculum}/api/v1/curriculum/courses/design`,
      learnerProfile
    );
  }

  recalibrateCourse(payload: { learner_profile: any; evaluation_signal: any }) {
    return this.http.post(
      `${this.endpoints.curriculum}/api/v1/curriculum/courses/recalibrate`,
      payload
    );
  }

  getMyCourses() {
    return this.http.get<any[]>(
      `${this.endpoints.curriculum}/api/v1/curriculum/courses/me`
    );
  }

  /** 🎯 Obtiene la ruta recomendada y recomendaciones personalizadas para un usuario */
  async getRecommendedPath(userId: string): Promise<RecommendedPathResponse> {
    try {
      const trainings = await firstValueFrom(
        this.http.get<QuickTraining[]>(
          `${this.endpoints.curriculum}/api/v1/training/`
        )
      );

      // Convertir entrenamientos en recomendaciones
      const recommendations: CurriculumRecommendation[] = trainings.map((t, index) => ({
        id: t.id.toString(),
        title: t.title,
        description: t.question,
        priority: index < 3 ? 'high' : index < 6 ? 'medium' : 'low',
        duration_minutes: 10,
        match_percentage: Math.max(70, 95 - index * 3),
        impact_level: index < 3 ? 'Alto' : 'Medio',
        competencia: (t as any).topic || 'Práctica Adaptativa'
      }));

      return {
        user_id: userId,
        recommendations,
        learning_path: null,
        insights: []
      };
    } catch (error) {
      console.error('Error al obtener entrenamientos de CURRICULUM:', error);
      throw error;
    }
  }

  /** 📚 Obtiene entrenamientos rápidos disponibles */
  async getQuickTrainings(): Promise<QuickTraining[]> {
    return firstValueFrom(
      this.http.get<QuickTraining[]>(`${this.endpoints.curriculum}/api/v1/training/`)
    );
  }
}
