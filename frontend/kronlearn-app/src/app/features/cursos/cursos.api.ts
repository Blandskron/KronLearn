import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { tokenStore } from '../../core/auth/token.store';

// === Tipos ===
export interface Nivel {
  id: number;
  nombre: string;
  descripcion: string | null;
  orden: number;
  superado: boolean;
  bloqueado: boolean;
}

export interface Curso {
  id: number;
  nombre: string;
  segmento: 'Alfa' | 'Beta' | 'Gamma';
  descripcion: string | null;
  niveles: Nivel[];
  superado?: boolean;
  bloqueado?: boolean; 
}

export interface Pregunta {
  id: number;
  pregunta: string;
  competencia: string;
  respuesta_a: string;
  respuesta_b: string;
  respuesta_c: string;
  respuesta_d: string;
  idea: string;
}

export interface EvaluacionPayload {
  nivel_id: number;
  respuestas: {
    pregunta_id: number;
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
   * 🔹 Obtener preguntas aleatorias de un nivel
   * GET /api/v1/niveles/{nivel_id}/preguntas?segmento=alfa&cantidad=30
   */
  async getPreguntas(
    nivelId: number,
    segmento: string,
    cantidad = 30
  ): Promise<Pregunta[]> {
    return firstValueFrom(
      this.http.get<Pregunta[]>(
        `${this.BASE}/niveles/${nivelId}/preguntas?segmento=${segmento}&cantidad=${cantidad}`,
        { headers: this.headers() }
      )
    );
  }

  /**
   * 🔹 Evaluar nivel
   * POST /api/v1/niveles/evaluar
   */
  async enviarEvaluacion(
    payload: EvaluacionPayload
  ): Promise<EvaluacionResponse> {
    return firstValueFrom(
      this.http.post<EvaluacionResponse>(
        `${this.BASE}/niveles/evaluar`,
        payload,
        { headers: this.headers() }
      )
    );
  }
}
