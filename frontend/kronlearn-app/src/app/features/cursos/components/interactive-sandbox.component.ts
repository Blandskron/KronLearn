import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { AiDisclosureBadgeComponent, BadgeComponent, BentoCardComponent } from '../../../design-system';
import { EvaluationApi, EvaluationSignalResponse } from '../../evaluation/evaluation.api';

@Component({
  selector: 'kl-interactive-sandbox',
  standalone: true,
  imports: [FormsModule, BentoCardComponent, BadgeComponent, AiDisclosureBadgeComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <kl-bento-card
      title="Laboratorio Práctico"
      [subtitle]="'Aplica lo aprendido en: ' + (topic() || 'este nivel')"
      [glass]="true"
    >
      <div card-actions class="kl-sandbox-badges">
        <kl-ai-badge />
        <kl-badge tone="cyan">Evaluación Formativa</kl-badge>
      </div>

      <div class="kl-sandbox-body">
        <label for="sandbox-submission"><strong>Tu solución o caso aplicado</strong></label>
        <textarea
          id="sandbox-submission"
          rows="5"
          [(ngModel)]="submission"
          placeholder="Redacta tu solución, pseudocódigo, análisis de caso o respuesta argumentada..."
        ></textarea>

        <div class="kl-sandbox-actions">
          <button type="button" class="btn btn-primary" (click)="runEvaluation()" [disabled]="running() || !submission.trim()">
            {{ running() ? 'Evaluando...' : 'Verificar solución' }}
          </button>
          <button type="button" class="btn btn-secondary" (click)="submission = ''; feedback.set(null)" [disabled]="running()">
            Limpiar
          </button>
        </div>

        @if (errorMsg()) {
          <p class="kl-sandbox-err" role="alert">{{ errorMsg() }}</p>
        }

        @if (feedback(); as fb) {
          <div class="kl-sandbox-result" role="status" aria-live="polite">
            <div class="kl-sandbox-score">
              <kl-badge [tone]="fb.objective_met ? 'emerald' : 'cyan'">
                Puntaje: {{ fb.overall_score }}% · {{ fb.objective_met ? 'Logrado' : 'En progreso' }}
              </kl-badge>
            </div>
            <p>{{ fb.personalized_feedback }}</p>
          </div>
        }
      </div>
    </kl-bento-card>
  `,
  styles: [`
    .kl-sandbox-badges { display: flex; gap: var(--space-2); flex-wrap: wrap; align-items: center; }
    .kl-sandbox-body { display: grid; gap: var(--space-3); }
    .kl-sandbox-body textarea {
      width: 100%; border-radius: var(--radius-md); padding: var(--space-3);
      border: 1px solid var(--border-subtle);
      background: var(--bg-surface-elevated); color: var(--text-primary); font-family: inherit;
    }
    .kl-sandbox-body textarea:focus-visible {
      outline: 2px solid var(--accent-primary, var(--accent-primary-solid));
      outline-offset: 2px;
    }
    .kl-sandbox-actions { display: flex; gap: var(--space-2); flex-wrap: wrap; }
    .kl-sandbox-err { color: var(--status-danger-text, var(--status-danger-text)); margin: 0; font-weight: 600; }
    .kl-sandbox-result {
      padding: var(--space-3); border-radius: var(--radius-md);
      border: 1px solid var(--border-subtle);
      background: var(--bg-canvas); color: var(--text-primary); display: grid; gap: var(--space-2);
    }
  `],
})
export class InteractiveSandboxComponent {
  readonly courseId = input<string>('general');
  readonly levelId = input<string>('general-level');
  readonly topic = input<string>('Aprendizaje General');

  private readonly evaluationApi = inject(EvaluationApi);

  submission = '';
  readonly running = signal(false);
  readonly errorMsg = signal('');
  readonly feedback = signal<EvaluationSignalResponse | null>(null);

  async runEvaluation(): Promise<void> {
    const text = this.submission.trim();
    if (!text || this.running()) return;
    this.running.set(true);
    this.errorMsg.set('');
    try {
      const res = await firstValueFrom(
        this.evaluationApi.evaluateRubric({
          course_id: String(this.courseId()),
          module_id: 'workspace-sandbox',
          level_id: String(this.levelId()),
          topic: this.topic() || 'Aprendizaje General',
          submission_text: text,
        })
      );
      this.feedback.set(res);
    } catch {
      this.errorMsg.set('No se pudo evaluar tu solución en este momento.');
    } finally {
      this.running.set(false);
    }
  }
}
