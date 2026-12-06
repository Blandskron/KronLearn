import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { tokenStore } from '../../core/auth/token.store';
import { CourseTree, Curso, cursoDesdeArbol } from './cursos.api';

// === Catálogo de instructores (learning-paths, auditoría Ciclo 5) ===

/** Curso publicado tal como lo ve un estudiante: sin preguntas ni claves. */
export interface CatalogCourse {
  id: string;
  topic: string;
  title: string;
  description: string;
  version: number;
  levels: string[];
  certifiable: boolean;
  enrolled: boolean;
  course_id: string | null;
}

export interface DraftQuestion {
  prompt: string;
  /** Letra (A–F) → texto. Las opciones vacías se descartan al publicar. */
  options: Record<string, string>;
  /** Letra elegida por el autor como respuesta correcta. */
  correct_option: string | null;
  explanation: string;
}

export interface DraftLevel {
  title: string;
  /** Lectura de la lección en Markdown; el estudiante la ve en el workspace al inscribirse. */
  content_markdown: string;
  estimated_minutes: number;
  learning_objectives: string[];
  passing_threshold: number;
  questions: DraftQuestion[];
}

export interface CatalogDraft {
  topic: string;
  title: string;
  description: string;
  levels: DraftLevel[];
}

export type CatalogStatus = 'draft' | 'published' | 'archived';

export interface AuthoringCourse extends CatalogDraft {
  id: string;
  status: CatalogStatus;
  published_version: number | null;
  has_unpublished_changes: boolean;
  versions: { version: number; published_at: string; enrollments: number }[];
  enrollments_total: number;
  pending_reviews: number;
  /** Lo que falta para publicar, ya redactado por el servidor. Vacío = se puede publicar. */
  publish_issues: string[];
  certifiable_when_published: boolean;
  updated_at: string;
}

export interface AuthoringSummary {
  id: string;
  topic: string;
  title: string;
  status: CatalogStatus;
  published_version: number | null;
  has_unpublished_changes: boolean;
  enrollments_total: number;
  pending_reviews: number;
  updated_at: string;
}

export type ReviewStatus = 'pending' | 'approved' | 'rejected';

export interface CertificateReview {
  id: string;
  course_id: string;
  catalog_course_id: string;
  course_title: string;
  student_name: string;
  average_score: number;
  status: ReviewStatus;
  note: string;
  requested_at: string;
  decided_at: string | null;
  certificate_code: string | null;
}

export const MIN_QUESTIONS_PER_LEVEL = 10;
export const MIN_LESSONS_FOR_CERTIFICATE = 10;

export function emptyQuestion(): DraftQuestion {
  return { prompt: '', options: { A: '', B: '', C: '', D: '' }, correct_option: null, explanation: '' };
}

export function emptyLevel(): DraftLevel {
  return {
    title: '',
    content_markdown: '',
    estimated_minutes: 20,
    learning_objectives: [],
    passing_threshold: 70,
    questions: [emptyQuestion()],
  };
}

@Injectable({ providedIn: 'root' })
export class CatalogApi {
  private readonly http = inject(HttpClient);
  private readonly services = inject(ENV_SERVICES, { optional: true }) ?? environment.services;
  private readonly BASE = `${this.services.levels}/api/v1/levels/catalog`;

  private headers(): HttpHeaders {
    const token = tokenStore().accessToken();
    let headers = new HttpHeaders({ 'Content-Type': 'application/json', Accept: 'application/json' });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  // --- Estudiantes ---
  listPublished(): Promise<CatalogCourse[]> {
    return firstValueFrom(this.http.get<CatalogCourse[]>(this.BASE, { headers: this.headers() }));
  }

  /** Idempotente: si ya estaba inscrito devuelve su curso. */
  async enroll(catalogId: string): Promise<Curso> {
    const tree = await firstValueFrom(
      this.http.post<CourseTree>(`${this.BASE}/${encodeURIComponent(catalogId)}/enroll`, {}, { headers: this.headers() })
    );
    return cursoDesdeArbol(tree);
  }

  // --- Autoría ---
  listMine(): Promise<AuthoringSummary[]> {
    return firstValueFrom(this.http.get<AuthoringSummary[]>(`${this.BASE}/authoring`, { headers: this.headers() }));
  }

  create(draft: CatalogDraft): Promise<AuthoringCourse> {
    return firstValueFrom(this.http.post<AuthoringCourse>(`${this.BASE}/authoring`, draft, { headers: this.headers() }));
  }

  get(id: string): Promise<AuthoringCourse> {
    return firstValueFrom(
      this.http.get<AuthoringCourse>(`${this.BASE}/authoring/${encodeURIComponent(id)}`, { headers: this.headers() })
    );
  }

  save(id: string, draft: CatalogDraft): Promise<AuthoringCourse> {
    return firstValueFrom(
      this.http.put<AuthoringCourse>(`${this.BASE}/authoring/${encodeURIComponent(id)}`, draft, { headers: this.headers() })
    );
  }

  publish(id: string): Promise<AuthoringCourse> {
    return firstValueFrom(
      this.http.post<AuthoringCourse>(`${this.BASE}/authoring/${encodeURIComponent(id)}/publish`, {}, { headers: this.headers() })
    );
  }

  archive(id: string): Promise<AuthoringCourse> {
    return firstValueFrom(
      this.http.post<AuthoringCourse>(`${this.BASE}/authoring/${encodeURIComponent(id)}/archive`, {}, { headers: this.headers() })
    );
  }

  remove(id: string): Promise<void> {
    return firstValueFrom(
      this.http.delete<void>(`${this.BASE}/authoring/${encodeURIComponent(id)}`, { headers: this.headers() })
    );
  }

  listReviews(status: ReviewStatus): Promise<CertificateReview[]> {
    return firstValueFrom(
      this.http.get<CertificateReview[]>(`${this.BASE}/reviews`, { headers: this.headers(), params: { status } })
    );
  }

  approveReview(id: string, note = ''): Promise<CertificateReview> {
    return firstValueFrom(
      this.http.post<CertificateReview>(
        `${this.BASE}/reviews/${encodeURIComponent(id)}/approve`,
        { note },
        { headers: this.headers() }
      )
    );
  }

  rejectReview(id: string, note: string): Promise<CertificateReview> {
    return firstValueFrom(
      this.http.post<CertificateReview>(
        `${this.BASE}/reviews/${encodeURIComponent(id)}/reject`,
        { note },
        { headers: this.headers() }
      )
    );
  }
}

/** Mensaje del servidor (`detail.message`) o uno genérico. */
export function mensajeServidor(err: unknown, fallback: string): string {
  const detail = (err as { error?: { detail?: unknown } })?.error?.detail;
  if (detail && typeof detail === 'object' && typeof (detail as { message?: unknown }).message === 'string') {
    return (detail as { message: string }).message;
  }
  return fallback;
}
