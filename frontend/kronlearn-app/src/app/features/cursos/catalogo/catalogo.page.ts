import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { BadgeComponent, StateViewComponent } from '../../../design-system';
import { CatalogApi, CatalogCourse, mensajeServidor } from '../catalog.api';

/**
 * Catálogo de cursos de instructores (auditoría learning-paths, Ciclo 5). Inscribirse crea una copia propia de
 * la versión publicada y lleva al workspace; si el estudiante ya estaba inscrito, el enlace abre su curso.
 */
@Component({
  standalone: true,
  selector: 'app-catalogo-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, BadgeComponent, StateViewComponent],
  template: `
    <section class="kl-catalog" aria-labelledby="kl-catalog-title">
      <header class="kl-catalog__header">
        <h1 id="kl-catalog-title">Catálogo de cursos</h1>
        <p>Cursos escritos por instructores. Al inscribirte recibes la versión publicada en ese momento.</p>
        <a routerLink="/cursos/list">Volver a Mis cursos</a>
      </header>

      @if (loading()) {
        <kl-state-view state="loading" />
      } @else if (error()) {
        <kl-state-view state="error" title="No pudimos cargar el catálogo" [message]="error()!" (retry)="load()" />
      } @else if (!courses().length) {
        <kl-state-view state="empty" title="Todavía no hay cursos publicados" message="Vuelve más tarde." />
      } @else {
        @if (enrollError()) {
          <p class="kl-catalog__error" role="alert">{{ enrollError() }}</p>
        }
        <ul class="kl-catalog__list">
          @for (c of courses(); track c.id) {
            <li class="kl-catalog__item">
              <h2 [id]="'cat-' + c.id">{{ c.title }}</h2>
              <p class="kl-catalog__meta">{{ c.topic }} · {{ c.levels.length }} {{ c.levels.length === 1 ? 'lección' : 'lecciones' }} · versión {{ c.version }}</p>
              @if (c.description) {
                <p>{{ c.description }}</p>
              }
              <kl-badge [tone]="c.certifiable ? 'gold' : 'neutral'">
                {{ c.certifiable ? 'Certificable con revisión del instructor' : 'Práctica · sin certificado' }}
              </kl-badge>
              <details>
                <summary>Ver lecciones</summary>
                <ol>
                  @for (lesson of c.levels; track $index) {
                    <li>{{ lesson }}</li>
                  }
                </ol>
              </details>
              @if (c.enrolled && c.course_id) {
                <a class="btn btn-secondary" [routerLink]="['/cursos', c.course_id, 'workspace']" [attr.aria-describedby]="'cat-' + c.id">
                  Ir al curso
                </a>
              } @else {
                <button
                  type="button"
                  class="btn btn-primary"
                  [attr.aria-describedby]="'cat-' + c.id"
                  [disabled]="enrolling() === c.id"
                  (click)="enroll(c)"
                >
                  {{ enrolling() === c.id ? 'Inscribiendo…' : 'Inscribirme' }}
                </button>
              }
            </li>
          }
        </ul>
      }
    </section>
  `,
  styles: [`
    :host { display: block; }
    .kl-catalog { max-width: 1100px; margin: 0 auto; padding: var(--space-6); display: grid; gap: var(--space-5); color: var(--text-primary); }
    .kl-catalog__header h1 { margin: 0; font-size: 1.75rem; }
    .kl-catalog__header p { margin: var(--space-2) 0; color: var(--text-secondary); }
    .kl-catalog__header a { color: var(--accent-primary); font-weight: 600; }
    .kl-catalog__list { list-style: none; margin: 0; padding: 0; display: grid; gap: var(--space-4); grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
    .kl-catalog__item { display: grid; gap: var(--space-3); align-content: start; justify-items: start; padding: var(--space-5); border-radius: var(--radius-lg); border: 1px solid var(--border-subtle); background: var(--bg-surface); }
    .kl-catalog__item h2 { margin: 0; font-size: 1.15rem; }
    .kl-catalog__item p { margin: 0; color: var(--text-secondary); }
    .kl-catalog__meta { font-size: 0.9rem; }
    .kl-catalog__item details summary { cursor: pointer; color: var(--accent-primary); font-weight: 600; }
    .kl-catalog__error { margin: 0; font-weight: 600; color: var(--status-danger-text); }
  `],
})
export class CatalogoPage implements OnInit {
  private readonly api = inject(CatalogApi);
  private readonly router = inject(Router);

  readonly courses = signal<CatalogCourse[]>([]);
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);
  readonly enrolling = signal<string | null>(null);
  readonly enrollError = signal<string | null>(null);

  ngOnInit(): void {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set(null);
    try {
      this.courses.set(await this.api.listPublished());
    } catch {
      this.error.set('Revisa tu conexión e inténtalo de nuevo.');
    } finally {
      this.loading.set(false);
    }
  }

  async enroll(course: CatalogCourse): Promise<void> {
    if (this.enrolling()) return;
    this.enrolling.set(course.id);
    this.enrollError.set(null);
    try {
      const curso = await this.api.enroll(course.id);
      void this.router.navigate(['/cursos', curso.id, 'workspace']);
    } catch (err) {
      this.enrollError.set(mensajeServidor(err, `No pudimos inscribirte en «${course.title}». Inténtalo de nuevo.`));
      void this.load();
    } finally {
      this.enrolling.set(null);
    }
  }
}
