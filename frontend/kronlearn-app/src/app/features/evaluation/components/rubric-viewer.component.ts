import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { AiDisclosureBadgeComponent, BadgeComponent, BentoCardComponent } from '../../../design-system';
import { EvaluationApi } from '../evaluation.api';

export interface RubricCriterionView {
  name: string;
  description: string;
  weight: number;
  score?: number;
}

@Component({
  selector: 'kl-rubric-viewer',
  standalone: true,
  imports: [FormsModule, BentoCardComponent, BadgeComponent, AiDisclosureBadgeComponent],
  providers: [EvaluationApi],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <kl-bento-card [title]="title() || 'Rúbrica de Evaluación'" [subtitle]="'Umbral de aprobación: ' + passingThreshold() + '%'">
      <div card-actions class="kl-rubric-actions">
        <kl-ai-badge [humanReviewAvailable]="true" />
        @if (overallScore() !== null) {
          <kl-badge [tone]="objectiveMet() ? 'emerald' : 'gold'">
            {{ overallScore() }}% · {{ objectiveMet() ? 'Aprobado' : 'En progreso' }}
          </kl-badge>
        }
      </div>

      <div class="kl-rubric-list">
        @for (c of criteria(); track c.name) {
          <div class="kl-rubric-item">
            <div class="kl-rubric-item__head">
              <strong>{{ c.name }}</strong>
              <kl-badge tone="indigo">Peso {{ (c.weight * 100).toFixed(0) }}%</kl-badge>
            </div>
            <p class="kl-muted">{{ c.description }}</p>
            @if (c.score !== undefined) {
              <p class="kl-score-line">Puntaje obtenido: <strong>{{ c.score }}%</strong></p>
            }
          </div>
        }
      </div>

      @if (evaluationId()) {
        <div class="kl-appeal-box">
          <button type="button" class="btn btn-secondary" (click)="showAppeal.set(!showAppeal())">
            Solicitar revisión humana (GDPR Art. 22)
          </button>
          @if (showAppeal()) {
            <form class="kl-appeal-form" (ngSubmit)="submitAppeal()">
              <label for="appeal-reason">Motivo de la solicitud</label>
              <textarea
                id="appeal-reason"
                name="reason"
                rows="2"
                [(ngModel)]="appealReason"
                placeholder="Explica brevemente qué criterio deseas que revise un evaluador humano..."
                required
              ></textarea>
              <button type="submit" class="btn btn-primary" [disabled]="submitting()">Enviar apelación</button>
            </form>
          }
          @if (appealStatus()) {
            <p class="kl-status" role="status">{{ appealStatus() }}</p>
          }
        </div>
      }
    </kl-bento-card>
  `,
  styles: [`
    .kl-rubric-actions { display: flex; gap: var(--space-2); flex-wrap: wrap; }
    .kl-rubric-list { display: grid; gap: var(--space-3); }
    .kl-rubric-item {
      padding: var(--space-3) var(--space-4);
      border-radius: var(--radius-md);
      background: var(--bg-surface-elevated);
      border: 1px solid var(--border-subtle);
    }
    .kl-rubric-item__head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: var(--space-2);
    }
    .kl-muted { margin: 4px 0 0; color: var(--text-secondary); font-size: 0.88rem; }
    .kl-score-line { margin: 6px 0 0; color: var(--knowledge-cyan); font-size: 0.85rem; }
    .kl-appeal-box { margin-top: var(--space-4); display: grid; gap: var(--space-3); }
    .kl-appeal-form { display: grid; gap: var(--space-2); }
    .kl-appeal-form textarea {
      padding: var(--space-3);
      border-radius: var(--radius-md);
      border: 1px solid var(--border-subtle);
      background: var(--bg-canvas);
      color: var(--text-primary);
    }
    .kl-status { margin: 0; color: var(--mastery-emerald); font-weight: 600; }
  `],
})
export class RubricViewerComponent {
  private readonly api = inject(EvaluationApi);

  readonly title = input<string>('');
  readonly passingThreshold = input<number>(70);
  readonly criteria = input<RubricCriterionView[]>([]);
  readonly overallScore = input<number | null>(null);
  readonly objectiveMet = input<boolean>(false);
  readonly evaluationId = input<string>('');

  readonly showAppeal = signal(false);
  readonly submitting = signal(false);
  readonly appealStatus = signal('');
  appealReason = '';

  async submitAppeal(): Promise<void> {
    const id = this.evaluationId().trim();
    const reason = this.appealReason.trim();
    if (!id || reason.length < 5) return;
    this.submitting.set(true);
    try {
      await firstValueFrom(this.api.requestHumanReview(id, reason));
      this.appealStatus.set('Solicitud enviada a revisión humana.');
      this.showAppeal.set(false);
    } catch {
      this.appealStatus.set('No se pudo enviar la solicitud en este momento.');
    } finally {
      this.submitting.set(false);
    }
  }
}
