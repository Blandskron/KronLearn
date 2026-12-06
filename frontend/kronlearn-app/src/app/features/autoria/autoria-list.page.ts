import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { BadgeComponent, StateViewComponent } from '../../design-system';
import { AuthoringSummary, CatalogApi, emptyLevel, mensajeServidor } from '../cursos/catalog.api';

const ESTADO: Record<AuthoringSummary['status'], { texto: string; tono: 'neutral' | 'emerald' | 'gold' }> = {
  draft: { texto: 'Borrador', tono: 'neutral' },
  published: { texto: 'Publicado', tono: 'emerald' },
  archived: { texto: 'Archivado', tono: 'gold' },
};

/** Mis cursos de catálogo: crear un borrador, abrirlo en el estudio y ver inscritos y revisiones pendientes. */
@Component({
  standalone: true,
  selector: 'app-autoria-list-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, RouterLink, BadgeComponent, StateViewComponent],
  template: `
    <section class="kl-authoring" aria-labelledby="kl-authoring-title">
      <header class="kl-authoring__header">
        <div>
          <h1 id="kl-authoring-title">Autoría de cursos</h1>
          <p>Escribe un borrador, publícalo y los estudiantes podrán inscribirse desde el catálogo.</p>
        </div>
        <a class="btn btn-secondary" routerLink="/autoria/revisiones">
          Revisiones de certificados
          @if (pendientes() > 0) { <span class="kl-authoring__count">({{ pendientes() }} pendientes)</span> }
        </a>
      </header>

      <form class="kl-authoring__new" (submit)="$event.preventDefault(); crear()" aria-labelledby="kl-new-title">
        <h2 id="kl-new-title">Nuevo curso</h2>
        <div class="kl-authoring__fields">
          <label for="new-topic">Tema</label>
          <input id="new-topic" name="topic" [(ngModel)]="tema" minlength="2" maxlength="255" required placeholder="Ej.: SQL" />
          <label for="new-title">Título</label>
          <input id="new-title" name="title" [(ngModel)]="titulo" minlength="2" maxlength="255" required placeholder="Ej.: Consultas SQL desde cero" />
        </div>
        @if (errorCrear()) {
          <p class="kl-authoring__error" role="alert">{{ errorCrear() }}</p>
        }
        <button type="submit" class="btn btn-primary" [disabled]="creando()">{{ creando() ? 'Creando…' : 'Crear borrador' }}</button>
      </form>

      <h2>Mis cursos</h2>
      @if (loading()) {
        <kl-state-view state="loading" />
      } @else if (error()) {
        <kl-state-view state="error" title="No pudimos cargar tus cursos" [message]="error()!" (retry)="load()" />
      } @else if (!cursos().length) {
        <kl-state-view state="empty" title="Aún no has creado cursos" message="Crea tu primer borrador con el formulario de arriba." />
      } @else {
        <ul class="kl-authoring__list">
          @for (c of cursos(); track c.id) {
            <li class="kl-authoring__item">
              <h3><a [routerLink]="['/autoria', c.id]">{{ c.title }}</a></h3>
              <p>{{ c.topic }}</p>
              <div class="kl-authoring__badges">
                <kl-badge [tone]="estado(c).tono">{{ estado(c).texto }}</kl-badge>
                @if (c.published_version) { <kl-badge tone="indigo">Versión {{ c.published_version }}</kl-badge> }
                @if (c.has_unpublished_changes) { <kl-badge tone="violet">Cambios sin publicar</kl-badge> }
              </div>
              <p>{{ c.enrollments_total }} {{ c.enrollments_total === 1 ? 'inscrito' : 'inscritos' }} · {{ c.pending_reviews }} revisiones pendientes</p>
              @if (!c.published_version) {
                @if (confirmarBorrado() === c.id) {
                  <p role="alert">¿Borrar el borrador «{{ c.title }}»? No se puede deshacer.</p>
                  <div class="kl-authoring__actions">
                    <button type="button" class="btn btn-primary" (click)="borrar(c)">Sí, borrar</button>
                    <button type="button" class="btn btn-secondary" (click)="confirmarBorrado.set(null)">Cancelar</button>
                  </div>
                } @else {
                  <button type="button" class="btn btn-secondary" (click)="confirmarBorrado.set(c.id)">
                    Borrar borrador<span class="sr-only"> «{{ c.title }}»</span>
                  </button>
                }
              }
            </li>
          }
        </ul>
      }
    </section>
  `,
  styles: [`
    :host { display: block; }
    .kl-authoring { max-width: 1100px; margin: 0 auto; padding: var(--space-6); display: grid; gap: var(--space-5); color: var(--text-primary); }
    .kl-authoring__header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: var(--space-4); }
    .kl-authoring__header h1 { margin: 0; font-size: 1.75rem; }
    .kl-authoring__header p, .kl-authoring__item p { margin: var(--space-1) 0 0; color: var(--text-secondary); }
    .kl-authoring__new, .kl-authoring__item { padding: var(--space-5); border-radius: var(--radius-lg); border: 1px solid var(--border-subtle); background: var(--bg-surface); display: grid; gap: var(--space-3); align-content: start; }
    .kl-authoring__new h2 { margin: 0; font-size: 1.15rem; }
    .kl-authoring__fields { display: grid; grid-template-columns: max-content 1fr; gap: var(--space-2) var(--space-3); align-items: center; }
    .kl-authoring__fields input { padding: 8px 10px; border-radius: var(--radius-md); border: 1px solid var(--border-strong); background: var(--bg-surface-elevated); color: inherit; }
    .kl-authoring__list { list-style: none; margin: 0; padding: 0; display: grid; gap: var(--space-4); grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
    .kl-authoring__item h3 { margin: 0; font-size: 1.1rem; }
    .kl-authoring__item h3 a { color: var(--accent-primary); }
    .kl-authoring__badges, .kl-authoring__actions { display: flex; flex-wrap: wrap; gap: var(--space-2); }
    .kl-authoring__error { margin: 0; font-weight: 600; color: var(--status-danger-text); }
    @media (max-width: 480px) { .kl-authoring { padding: var(--space-4); } .kl-authoring__fields { grid-template-columns: 1fr; } }
  `],
})
export class AutoriaListPage implements OnInit {
  private readonly api = inject(CatalogApi);
  private readonly router = inject(Router);

  readonly cursos = signal<AuthoringSummary[]>([]);
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);
  readonly creando = signal(false);
  readonly errorCrear = signal<string | null>(null);
  readonly confirmarBorrado = signal<string | null>(null);
  readonly pendientes = computed(() => this.cursos().reduce((n, c) => n + c.pending_reviews, 0));

  tema = '';
  titulo = '';

  ngOnInit(): void {
    void this.load();
  }

  estado(c: AuthoringSummary) {
    return ESTADO[c.status];
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set(null);
    try {
      this.cursos.set(await this.api.listMine());
    } catch {
      this.error.set('Revisa tu conexión e inténtalo de nuevo.');
    } finally {
      this.loading.set(false);
    }
  }

  async crear(): Promise<void> {
    if (this.creando()) return;
    if (this.tema.trim().length < 2 || this.titulo.trim().length < 2) {
      this.errorCrear.set('Escribe un tema y un título de al menos 2 caracteres.');
      return;
    }
    this.creando.set(true);
    this.errorCrear.set(null);
    try {
      const curso = await this.api.create({
        topic: this.tema.trim(),
        title: this.titulo.trim(),
        description: '',
        levels: [emptyLevel()],
      });
      void this.router.navigate(['/autoria', curso.id]);
    } catch (err) {
      this.errorCrear.set(mensajeServidor(err, 'No pudimos crear el borrador. Inténtalo de nuevo.'));
    } finally {
      this.creando.set(false);
    }
  }

  async borrar(c: AuthoringSummary): Promise<void> {
    this.confirmarBorrado.set(null);
    try {
      await this.api.remove(c.id);
      this.cursos.update((list) => list.filter((x) => x.id !== c.id));
    } catch (err) {
      this.error.set(mensajeServidor(err, 'No pudimos borrar el borrador.'));
    }
  }
}
