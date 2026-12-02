import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { tokenStore } from '../../core/auth/token.store';

// === Tipos ===
export interface Nivel {
  id: string | number;
  nombre: string;
  descripcion: string | null;
  orden: number;
  superado: boolean;
  bloqueado: boolean;
}

export interface Curso {
  id: string | number;
  nombre: string;
  segmento: 'Alfa' | 'Beta' | 'Gamma';
  descripcion: string | null;
  niveles: Nivel[];
  superado?: boolean;
  bloqueado?: boolean; 
}

export interface Pregunta {
  id: string | number;
  pregunta: string;
  competencia: string;
  respuesta_a: string;
  respuesta_b: string;
  respuesta_c: string;
  respuesta_d: string;
  idea: string;
}

export interface EvaluacionPayload {
  nivel_id: string | number;
  respuestas: {
    pregunta_id: string | number;
    seleccionada: string;
    correcta: string;
  }[];
}

export interface StrengthItem {
  area: string;
  detail: string;
}

export interface GrowthAreaItem {
  area: string;
  detail: string;
}

export interface RecommendationItem {
  title: string;
  desc: string;
}

export interface EvaluacionResponse {
  nivel_id: number;
  superado: boolean;
  feedback: string;
  score?: number;
  threshold?: number;
  strengths?: StrengthItem[];
  growth_areas?: GrowthAreaItem[];
  recommendations?: RecommendationItem[];
}

// === API Service ===
@Injectable({ providedIn: 'root' })
export class CursosApi {
  private http = inject(HttpClient);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly BASE = `${this.services.levels}/api/v1`;

  private headers(): HttpHeaders {
    const token = tokenStore().accessToken() || (typeof window !== 'undefined' ? localStorage.getItem('token') : null);
    let headers = new HttpHeaders({
      'Content-Type': 'application/json',
      Accept: 'application/json',
    });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  /**
   * 🔹 Listar certificaciones según segmento
   * GET /api/v1/certificaciones?segmento=alfa
   */
  async getCursos(segmento: string): Promise<Curso[]> {
    return firstValueFrom(
      this.http.get<{ segmento: string; certificaciones: Curso[] }>(
        `${this.BASE}/certificaciones?segmento=${segmento}`,
        { headers: this.headers() }
      )
    ).then((res) => res.certificaciones);
  }

  /**
   * 🔹 Obtener preguntas de un nivel
   * GET /api/v1/levels/{nivel_id}/questions
   */
  async getPreguntas(
    nivelId: string | number,
    _segmento: string,
    _cantidad = 30
  ): Promise<Pregunta[]> {
    const raw = await firstValueFrom(
      this.http.get<
        Array<{
          id: string;
          level_id: string;
          prompt: string;
          options: Record<string, string>;
          hint?: string;
          explanation?: string;
        }>
      >(`${this.BASE}/levels/${nivelId}/questions`, { headers: this.headers() })
    );
    return raw.map((q) => ({
      id: q.id,
      pregunta: q.prompt,
      competencia: 'Evaluación de Nivel',
      respuesta_a: q.options['A'] ?? q.options['a'] ?? '',
      respuesta_b: q.options['B'] ?? q.options['b'] ?? '',
      respuesta_c: q.options['C'] ?? q.options['c'] ?? '',
      respuesta_d: q.options['D'] ?? q.options['d'] ?? '',
      idea:
        q.hint?.trim() ||
        q.explanation?.trim() ||
        'Analiza el objetivo principal de este nivel y descarta las opciones que contradicen la práctica.',
    }));
  }

  /**
   * 🔹 Evaluar nivel en servidor
   * POST /api/v1/levels/evaluate
   */
  async enviarEvaluacion(
    payload: EvaluacionPayload
  ): Promise<EvaluacionResponse> {
    const res = await firstValueFrom(
      this.http.post<{
        level_id: string;
        score: number;
        threshold: number;
        passed: boolean;
        feedback: string;
      }>(
        `${this.BASE}/levels/evaluate`,
        {
          level_id: String(payload.nivel_id),
          answers: payload.respuestas.map((r) => ({
            question_id: String(r.pregunta_id),
            selected_option: r.seleccionada.toUpperCase(),
          })),
        },
        { headers: this.headers() }
      )
    );
    return {
      nivel_id: Number(res.level_id) || 0,
      superado: res.passed,
      feedback: res.feedback,
      score: res.score,
      threshold: res.threshold,
    };
  }
}
