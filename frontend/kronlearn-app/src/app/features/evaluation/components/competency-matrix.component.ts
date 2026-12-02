import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { BadgeComponent, BentoCardComponent, ProgressTrackerComponent } from '../../../design-system';

export interface CompetencyItem {
  name: string;
  score: number;
}

@Component({
  selector: 'kl-competency-matrix',
  standalone: true,
  imports: [BentoCardComponent, BadgeComponent, ProgressTrackerComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <kl-bento-card title="Matriz de Competencias" subtitle="Evolución por criterio y nivel de dominio alcanzado.">
      <div class="kl-comp-grid">
        @for (item of items(); track item.name) {
          <div class="kl-comp-row">
            <div class="kl-comp-row__head">
              <strong>{{ item.name }}</strong>
              <kl-badge [tone]="item.score >= 70 ? 'emerald' : 'cyan'">
                {{ item.score >= 70 ? 'Dominado' : 'En desarrollo' }}
              </kl-badge>
            </div>
            <kl-progress-tracker [completed]="item.score" [total]="100" label="Nivel de dominio" />
          </div>
        }
      </div>
    </kl-bento-card>
  `,
  styles: [`
    .kl-comp-grid { display: grid; gap: var(--space-4); }
    .kl-comp-row {
      padding: var(--space-3) var(--space-4);
      border-radius: var(--radius-md);
      background: var(--bg-surface-elevated);
      border: 1px solid var(--border-subtle);
      display: grid;
      gap: var(--space-2);
    }
    .kl-comp-row__head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: var(--space-2);
    }
  `],
})
export class CompetencyMatrixComponent {
  readonly items = input<CompetencyItem[]>([]);
}
