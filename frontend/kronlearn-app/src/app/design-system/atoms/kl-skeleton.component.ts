import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'kl-skeleton',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div
      class="kl-skeleton"
      [class]="'kl-skeleton kl-skeleton--' + shape()"
      [style.width]="width()"
      [style.height]="height()"
      role="status"
      aria-label="Cargando contenido"
    ></div>
  `,
  styles: [`
    .kl-skeleton {
      background: linear-gradient(90deg, var(--bg-surface-elevated) 25%, var(--border-subtle) 50%, var(--bg-surface-elevated) 75%);
      background-size: 200% 100%;
      animation: kl-shimmer 1.4s ease infinite;
    }
    .kl-skeleton--text { border-radius: var(--radius-sm); }
    .kl-skeleton--card { border-radius: var(--radius-lg); }
    .kl-skeleton--circle { border-radius: var(--radius-full); }
    @keyframes kl-shimmer {
      0% { background-position: 200% 0; }
      100% { background-position: -200% 0; }
    }
  `],
})
export class KlSkeletonComponent {
  readonly shape = input<'text' | 'card' | 'circle'>('text');
  readonly width = input<string>('100%');
  readonly height = input<string>('16px');
}
