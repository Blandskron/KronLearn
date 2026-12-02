import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

@Component({
  selector: 'kl-progress-tracker',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="kl-progress">
      <div class="kl-progress__meta">
        <span>{{ label() }}</span>
        <strong>{{ percentage() }}% ({{ completed() }}/{{ total() }})</strong>
      </div>
      <div
        class="kl-progress__track"
        role="progressbar"
        [attr.aria-label]="label()"
        [attr.aria-valuenow]="percentage()"
        aria-valuemin="0"
        aria-valuemax="100"
      >
        <div class="kl-progress__fill" [style.width.%]="percentage()"></div>
      </div>
    </div>
  `,
  styles: [`
    .kl-progress { display: grid; gap: var(--space-2); }
    .kl-progress__meta {
      display: flex;
      justify-content: space-between;
      font-size: 0.82rem;
      color: var(--text-secondary);
    }
    .kl-progress__track {
      height: 8px;
      border-radius: 999px;
      background: var(--bg-surface-elevated);
      overflow: hidden;
    }
    .kl-progress__fill {
      height: 100%;
      border-radius: 999px;
      background: linear-gradient(90deg, var(--kron-indigo), var(--knowledge-cyan), var(--mastery-emerald));
      transition: width var(--transition-normal);
    }
  `],
})
export class ProgressTrackerComponent {
  readonly completed = input<number>(0);
  readonly total = input<number>(0);
  readonly label = input<string>('Progreso de aprendizaje');

  readonly percentage = computed(() => {
    const t = this.total();
    if (t <= 0) return 0;
    return Math.min(100, Math.max(0, Math.round((this.completed() / t) * 100)));
  });
}
