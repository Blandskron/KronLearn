import { DatePipe, DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { StateViewComponent } from '../../design-system';
import { CatalogApi, CertificateReview, ReviewStatus, mensajeServidor } from '../cursos/catalog.api';

const FILTROS: { estado: ReviewStatus; texto: string }[] = [
  { estado: 'pending', texto: 'Pendientes' },
  { estado: 'approved', texto: 'Aprobadas' },
  { estado: 'rejected', texto: 'Rechazadas' },
];

/**
 * Revisiones de certificados de mis cursos de catálogo (auditoría learning-paths, Ciclo 5). Aprobar emite el
 * certificado; rechazar exige un comentario que el estudiante verá junto a su curso.
 */
@Component({
  standalone: true,
  selector: 'app-revisiones-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, RouterLink, DatePipe, DecimalPipe, StateViewComponent],
  template: `
    <section class="kl-reviews" aria-labelledby="kl-reviews-title">
      <header>
        <a routerLink="/autoria">Volver a mis cursos</a>
        <h1 id="kl-reviews-title">Revisiones de certificados</h1>
        <p>Estudiantes que completaron uno de tus cursos de catálogo con el criterio de certificado.</p>
      </header>

      <div class="kl-reviews__tabs" role="group" aria-label="Filtrar revisiones">
        @for (f of filtros; track f.estado) {
          <button type="button" class="btn" [class.btn-primary]="estado() === f.estado" [class.btn-secondary]="estado() !== f.estado"
                  [attr.aria-pressed]="estado() === f.estado" (click)="filtrar(f.estado)">{{ f.texto }}</button>
        }
      </div>

      <p class="sr-only" role="status" aria-live="polite">{{ aviso() }}</p>
      @if (errorAccion()) {
        <p class="kl-reviews__error" role="alert">{{ errorAccion() }}</p>
      }

      @if (loading()) {
        <kl-state-view state="loading" />
      } @else if (error()) {
        <kl-state-view state="error" title="No pudimos cargar las revisiones" [message]="error()!" (retry)="load()" />
      } @else if (!reviews().length) {
        <kl-state-view state="empty" title="No hay revisiones en esta lista" message="Aparecerán cuando un estudiante complete uno de tus cursos." />
      } @else {
        <ul class="kl-reviews__list">
          @for (r of reviews(); track r.id) {
            <li class="kl-reviews__item">
              <h2 [id]="'rev-' + r.id">{{ r.student_name }} · {{ r.course_title }}</h2>
              <p>Promedio {{ r.average_score | number: '1.0-1' }} % · pidió el certificado el {{ r.requested_at | date: 'mediumDate' }}</p>
              @if (r.status === 'approved') {
                <p>Aprobado. Certificado {{ r.certificate_code }}.</p>
              } @else if (r.status === 'rejected') {
                <p>Rechazado: {{ r.note }}</p>
              } @else {
                <label [for]="'note-' + r.id">Comentario para el estudiante (obligatorio para rechazar)</label>
                <textarea [id]="'note-' + r.id" rows="2" maxlength="1000" [(ngModel)]="notas[r.id]"></textarea>
                <div class="kl-reviews__actions">
                  <button type="button" class="btn btn-primary" [disabled]="trabajando() === r.id" [attr.aria-describedby]="'rev-' + r.id" (click)="aprobar(r)">
                    {{ trabajando() === r.id ? 'Emitiendo…' : 'Aprobar y emitir certificado' }}
                  </button>
                  <button type="button" class="btn btn-secondary" [disabled]="trabajando() === r.id" [attr.aria-describedby]="'rev-' + r.id" (click)="rechazar(r)">
                    Rechazar
                  </button>
                </div>
              }
            </li>
          }
        </ul>
      }
    </section>
  `,
  styles: [`
    :host { display: block; }
    .kl-reviews { max-width: 900px; margin: 0 auto; padding: var(--space-6); display: grid; gap: var(--space-4); color: var(--text-primary); }
    .kl-reviews header a { color: var(--accent-primary); font-weight: 600; }
    .kl-reviews h1 { margin: var(--space-2) 0; font-size: 1.6rem; }
    .kl-reviews header p, .kl-reviews__item p { margin: 0; color: var(--text-secondary); }
    .kl-reviews__tabs, .kl-reviews__actions { display: flex; flex-wrap: wrap; gap: var(--space-2); }
    .kl-reviews__list { list-style: none; margin: 0; padding: 0; display: grid; gap: var(--space-3); }
    .kl-reviews__item { display: grid; gap: var(--space-2); padding: var(--space-5); border-radius: var(--radius-lg); border: 1px solid var(--border-subtle); background: var(--bg-surface); }
    .kl-reviews__item h2 { margin: 0; font-size: 1.1rem; }
    .kl-reviews__item textarea { width: 100%; padding: 8px 10px; border-radius: var(--radius-md); border: 1px solid var(--border-strong); background: var(--bg-surface-elevated); color: inherit; font: inherit; }
    .kl-reviews__error { margin: 0; font-weight: 600; color: var(--status-danger-text); }
  `],
})
export class RevisionesPage implements OnInit {
  private readonly api = inject(CatalogApi);

  readonly filtros = FILTROS;
  readonly estado = signal<ReviewStatus>('pending');
  readonly reviews = signal<CertificateReview[]>([]);
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);
  readonly errorAccion = signal<string | null>(null);
  readonly aviso = signal('');
  readonly trabajando = signal<string | null>(null);
  notas: Record<string, string> = {};

  ngOnInit(): void {
    void this.load();
  }

  filtrar(estado: ReviewStatus): void {
    this.estado.set(estado);
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set(null);
    try {
      this.reviews.set(await this.api.listReviews(this.estado()));
    } catch (err) {
      this.error.set(mensajeServidor(err, 'Revisa tu conexión e inténtalo de nuevo.'));
    } finally {
      this.loading.set(false);
    }
  }

  async aprobar(r: CertificateReview): Promise<void> {
    await this.decidir(r, () => this.api.approveReview(r.id, (this.notas[r.id] ?? '').trim()), 'aprobado');
  }

  async rechazar(r: CertificateReview): Promise<void> {
    const nota = (this.notas[r.id] ?? '').trim();
    if (nota.length < 5) {
      this.errorAccion.set(`Para rechazar el certificado de ${r.student_name}, explica qué debe mejorar (al menos 5 caracteres).`);
      return;
    }
    await this.decidir(r, () => this.api.rejectReview(r.id, nota), 'rechazado');
  }

  private async decidir(r: CertificateReview, call: () => Promise<CertificateReview>, verbo: string): Promise<void> {
    if (this.trabajando()) return;
    this.trabajando.set(r.id);
    this.errorAccion.set(null);
    try {
      await call();
      this.reviews.update((list) => list.filter((x) => x.id !== r.id));
      this.aviso.set(`Certificado de ${r.student_name} ${verbo}.`);
    } catch (err) {
      this.errorAccion.set(mensajeServidor(err, 'No pudimos guardar la decisión. Inténtalo de nuevo.'));
    } finally {
      this.trabajando.set(null);
    }
  }
}
