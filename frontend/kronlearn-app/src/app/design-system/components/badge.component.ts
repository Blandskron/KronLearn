import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/**
 * Tonos del chip. Los nombres heredados se conservan y se mapean a la paleta lúdica:
 * indigo/cyan → azul informativo, violet → IA, emerald → verde de marca,
 * gold → amarillo XP, energy → naranja racha, danger → rojo.
 */
export type BadgeTone = 'indigo' | 'violet' | 'cyan' | 'emerald' | 'gold' | 'energy' | 'danger' | 'neutral';

@Component({
  selector: 'kl-badge',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <span class="kl-badge" [attr.data-tone]="tone()">
      <ng-content />
    </span>
  `,
  styles: [`
    .kl-badge {
      --_bg: var(--bg-surface-elevated);
      --_fg: var(--text-secondary);
      display: inline-flex;
      align-items: center;
      gap: var(--space-1);
      padding: 4px 12px;
      border-radius: var(--radius-full);
      font-size: var(--kl-text-xs);
      font-weight: var(--kl-weight-heavy);
      letter-spacing: 0.01em;
      line-height: 1.4;
      background: var(--_bg);
      color: var(--_fg);
    }
    .kl-badge[data-tone="indigo"],
    .kl-badge[data-tone="cyan"] { --_bg: var(--tint-info); --_fg: var(--accent-info); }
    .kl-badge[data-tone="violet"] { --_bg: var(--tint-ai); --_fg: var(--accent-ai); }
    .kl-badge[data-tone="emerald"] { --_bg: var(--tint-success); --_fg: var(--status-success-text); }
    .kl-badge[data-tone="gold"] { --_bg: var(--tint-warning); --_fg: var(--status-warning-text); }
    .kl-badge[data-tone="energy"] { --_bg: var(--tint-energy); --_fg: var(--status-energy-text); }
    .kl-badge[data-tone="danger"] { --_bg: var(--tint-danger); --_fg: var(--status-danger-text); }
  `],
})
export class BadgeComponent {
  readonly tone = input<BadgeTone>('neutral');
}
