import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { tokenStore } from '../../core/auth/token.store';

// === Contrato de learning-paths (kronlearn-shared `CourseTreeContract` 1.0.0) ===
export type LevelState = 'locked' | 'available' | 'in_progress' | 'passed';

export interface LevelNode {
  id: string;
  order_index: number;
  title: string;
  passing_threshold: number;
  state: LevelState;
  best_score: number | null;
}

/** Revisión del instructor previa al certificado de un curso de catálogo (Ciclo 5). */
export type RevisionCertificado = 'pending' | 'approved' | 'rejected';

export interface CourseTree {
  schema_version: string;
  course_id: string;
  topic: string;
  title: string;
  description: string;
  /** catalog: copia de una versión del catálogo de un instructor (Ciclo 5). */
  source: 'blueprint' | 'authoring' | 'catalog';
  /** Origen de las preguntas (Ciclo 3); ausente o null en cursos anteriores. */
  question_source?: 'llm' | 'mixed' | 'template' | null;
  certifiable: boolean;
  completed: boolean;
  completed_at: string | null;
  certificate_code: string | null;
  certificate_review?: RevisionCertificado | null;
  certificate_review_note?: string | null;
  levels: LevelNode[];
}

// === Modelo de vista de las páginas de cursos (se deriva del contrato, nunca al revés) ===
export interface Nivel {
  id: string;
  nombre: string;
  descripcion: string | null;
  orden: number;
  estado: LevelState;
  superado: boolean;
  bloqueado: boolean;
  mejorPuntaje: number | null;
}

export interface Curso {
  id: string;
  nombre: string;
  tema: string;
  descripcion: string | null;
  niveles: Nivel[];
  superado: boolean;
  bloqueado: boolean;
  /** false en cursos de práctica (autoría o solo preguntas de respaldo): no emiten certificado. */
  certificable: boolean;
  /** true si ninguna pregunta se pudo generar y el curso usa solo plantillas de respaldo. */
  preguntasDeRespaldo: boolean;
  /** Curso de catálogo del que el estudiante se inscribió. */
  delCatalogo: boolean;
  /** Estado de la revisión del instructor (solo catálogo, al completar) y su comentario si la rechazó. */
  revision: RevisionCertificado | null;
  notaRevision: string | null;
  certificado: string | null;
}

export function cursoDesdeArbol(tree: CourseTree): Curso {
  return {
    id: tree.course_id,
    nombre: tree.title,
    tema: tree.topic,
    descripcion: tree.description || null,
    niveles: [...tree.levels]
      .sort((a, b) => a.order_index - b.order_index)
      .map((lvl) => ({
        id: lvl.id,
        nombre: lvl.title,
        descripcion: null,
        orden: lvl.order_index,
        estado: lvl.state,
        superado: lvl.state === 'passed',
        bloqueado: lvl.state === 'locked',
        mejorPuntaje: lvl.best_score,
      })),
    superado: tree.completed,
    bloqueado: false,
    certificable: tree.certifiable,
    preguntasDeRespaldo: tree.question_source === 'template',
    delCatalogo: tree.source === 'catalog',
    revision: tree.certificate_review ?? null,
    notaRevision: tree.certificate_review_note ?? null,
    certificado: tree.certificate_code,
  };
}

export interface Pregunta {
  id: string | number;
  pregunta: string;
  competencia: string;
  respuesta_a: string;
  respuesta_b: string;
  respuesta_c: string;
  respuesta_d: string;
}

export interface EvaluacionPayload {
  nivel_id: string | number;
  respuestas: {
    pregunta_id: string | number;
    seleccionada: string;
  }[];
}

/** Resultado de una pregunta: el servidor revela si acertaste y la explicación, nunca la letra correcta. */
export interface ResultadoPregunta {
  question_id: string;
  correct: boolean;
  explanation: string;
}

/** Respuesta de POST /levels/evaluate tal como la envía learning-paths (sin datos inventados). */
export interface EvaluacionResponse {
  level_id: string;
  course_id: string;
  score: number;
  threshold: number;
  passed: boolean;
  course_completed: boolean;
  feedback: string;
  certificate_code: string | null;
  /** pending: curso de catálogo completado cuyo certificado espera la revisión del instructor. */
  certificate_review?: RevisionCertificado | null;
  /** false en cursos de práctica: no otorgan puntos ni certificado. */
  certifiable: boolean;
  question_results: ResultadoPregunta[];
}

// === API Service ===
@Injectable({ providedIn: 'root' })
export class CursosApi {
  private http = inject(HttpClient);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly BASE = `${this.services.levels}/api/v1`;

  private headers(): HttpHeaders {
    const token = tokenStore().accessToken();
    let headers = new HttpHeaders({
      'Content-Type': 'application/json',
      Accept: 'application/json',
    });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  /**
   * 🔹 Cursos del estudiante con su estado por nivel y certificado
   * GET /api/v1/levels/me (`CourseTreeContract`)
   */
  async getCursos(): Promise<Curso[]> {
    const trees = await firstValueFrom(
      this.http.get<CourseTree[]>(`${this.BASE}/levels/me`, { headers: this.headers() })
    );
    return trees.map(cursoDesdeArbol);
  }

  /**
   * 🔹 Obtener preguntas de un nivel
   * GET /api/v1/levels/{nivel_id}/questions
   */
  async getPreguntas(nivelId: string | number): Promise<Pregunta[]> {
    const raw = await firstValueFrom(
      this.http.get<
        Array<{
          id: string;
          level_id: string;
          prompt: string;
          options: Record<string, string>;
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
    }));
  }

  /**
   * 🔹 Evaluar nivel en servidor
   * POST /api/v1/levels/evaluate
   */
  async enviarEvaluacion(
    payload: EvaluacionPayload
  ): Promise<EvaluacionResponse> {
    return firstValueFrom(
      this.http.post<EvaluacionResponse>(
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
  }
}
