import { HttpClient } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, Input, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../../core/config/environment.token';
import { BadgeComponent, BentoCardComponent } from '../../../design-system';

@Component({
  selector: 'kl-interactive-sandbox',
  standalone: true,
  imports: [FormsModule, BentoCardComponent, BadgeComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <kl-bento-card
      title="Laboratorio Práctico"
      [subtitle]="'Aplica lo aprendido en: ' + (topic || 'este nivel')"
      [glass]="true"
    >
      <div card-actions>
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
          <div class="kl-sandbox-result" role="status">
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
    .kl-sandbox-body { display: grid; gap: 12px; }
    .kl-sandbox-body textarea {
      width: 100%; border-radius: 10px; padding: 10px 12px;
      border: 1px solid var(--border-subtle, #334155);
      background: var(--surface-elevated, #0f172a); color: inherit; font-family: inherit;
    }
    .kl-sandbox-actions { display: flex; gap: 10px; flex-wrap: wrap; }
    .kl-sandbox-err { color: #f87171; margin: 0; }
    .kl-sandbox-result { padding: 12px; border-radius: 10px; background: rgba(16, 185, 129, 0.08); display: grid; gap: 8px; }
  `],
})
export class InteractiveSandboxComponent {
  @Input() courseId = 'general';
  @Input() levelId = 'general-level';
  @Input() topic = 'Aprendizaje General';

  private readonly http = inject(HttpClient);
  private readonly endpoints = inject(ENV_SERVICES);

  submission = '';
  readonly running = signal(false);
  readonly errorMsg = signal('');
  readonly feedback = signal<{ overall_score: number; objective_met: boolean; personalized_feedback: string } | null>(null);

  async runEvaluation(): Promise<void> {
    const text = this.submission.trim();
    if (!text || this.running()) return;
    this.running.set(true);
    this.errorMsg.set('');
    try {
      const res = await firstValueFrom(
        this.http.post<{ overall_score: number; objective_met: boolean; personalized_feedback: string }>(
          `${this.endpoints.evaluation}/api/v1/evaluation/evaluate-rubric`,
          {
            course_id: String(this.courseId),
            module_id: 'workspace-sandbox',
            level_id: String(this.levelId),
            topic: this.topic || 'Aprendizaje General',
            submission_text: text,
          }
        )
      );
      this.feedback.set(res);
    } catch {
      this.errorMsg.set('No se pudo evaluar tu solución en este momento.');
    } finally {
      this.running.set(false);
    }
  }
}
