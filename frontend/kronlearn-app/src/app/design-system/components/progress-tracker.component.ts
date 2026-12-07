import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export type ProgressTone = 'brand' | 'info' | 'warning' | 'energy' | 'ai';

/** Barra de progreso gruesa con brillo superior (estilo lección gamificada). */
@Component({
  selector: 'kl-progress-tracker',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="kl-progress" [attr.data-tone]="tone()">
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
    .kl-progress { --_fill: var(--kl-progress-fill); display: grid; gap: var(--space-2); }
    .kl-progress[data-tone="info"] { --_fill: var(--kl-blue-500); }
    .kl-progress[data-tone="warning"] { --_fill: var(--kl-yellow-400); }
    .kl-progress[data-tone="energy"] { --_fill: var(--kl-orange-500); }
    .kl-progress[data-tone="ai"] { --_fill: var(--kl-purple-500); }
    .kl-progress__meta {
      display: flex;
      justify-content: space-between;
      gap: var(--space-3);
      font-size: var(--kl-text-sm);
      color: var(--text-secondary);
    }
    .kl-progress__meta strong { color: var(--text-primary); }
    .kl-progress__track {
      position: relative;
      height: var(--kl-progress-height);
      border-radius: var(--radius-full);
      background: var(--bg-surface-elevated);
      overflow: hidden;
    }
    .kl-progress__fill {
      position: relative;
      height: 100%;
      min-width: 0;
      border-radius: var(--radius-full);
      background: var(--_fill);
      transition: width var(--transition-slow);
    }
    .kl-progress__fill::after {
      content: '';
      position: absolute;
      top: 3px;
      left: 8px;
      right: 8px;
      height: 4px;
      border-radius: var(--radius-full);
      background: rgba(255, 255, 255, 0.35);
    }
  `],
})
export class ProgressTrackerComponent {
  readonly completed = input<number>(0);
  readonly total = input<number>(0);
  readonly label = input<string>('Progreso de aprendizaje');
  readonly tone = input<ProgressTone>('brand');

  readonly percentage = computed(() => {
    const t = this.total();
    if (t <= 0) return 0;
    return Math.min(100, Math.max(0, Math.round((this.completed() / t) * 100)));
  });
}
