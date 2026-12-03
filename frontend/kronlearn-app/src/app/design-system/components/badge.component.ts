import { ChangeDetectionStrategy, Component, input } from '@angular/core';

export type BadgeTone = 'indigo' | 'violet' | 'cyan' | 'emerald' | 'gold' | 'danger' | 'neutral';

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
      display: inline-flex;
      align-items: center;
      gap: var(--space-1);
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 700;
      border: 1px solid var(--border-subtle);
      background: var(--bg-surface-elevated);
      color: var(--text-secondary);
    }
    .kl-badge[data-tone="indigo"] {
      background: rgba(99, 102, 241, 0.16);
      border-color: rgba(99, 102, 241, 0.4);
      color: #a5b4fc;
    }
    .kl-badge[data-tone="violet"] {
      background: rgba(139, 92, 246, 0.16);
      border-color: rgba(139, 92, 246, 0.4);
      color: #c4b5fd;
    }
    .kl-badge[data-tone="cyan"] {
      background: rgba(34, 211, 238, 0.14);
      border-color: rgba(34, 211, 238, 0.35);
      color: var(--knowledge-cyan);
    }
    .kl-badge[data-tone="emerald"] {
      background: rgba(16, 185, 129, 0.16);
      border-color: rgba(16, 185, 129, 0.4);
      color: #6ee7b7;
    }
    .kl-badge[data-tone="gold"] {
      background: rgba(245, 158, 11, 0.16);
      border-color: rgba(245, 158, 11, 0.4);
      color: #fcd34d;
    }
    .kl-badge[data-tone="danger"] {
      background: rgba(244, 63, 94, 0.16);
      border-color: rgba(244, 63, 94, 0.45);
      color: #fda4af;
    }

    :host-context([data-theme="light"]) .kl-badge[data-tone="indigo"] {
      background: rgba(79, 70, 229, 0.12);
      color: #3730a3;
    }
    :host-context([data-theme="light"]) .kl-badge[data-tone="violet"] {
      background: rgba(124, 58, 237, 0.12);
      color: #5b21b6;
    }
    :host-context([data-theme="light"]) .kl-badge[data-tone="cyan"] {
      background: rgba(8, 145, 178, 0.12);
      color: #155e75;
    }
    :host-context([data-theme="light"]) .kl-badge[data-tone="emerald"] {
      background: rgba(5, 150, 105, 0.12);
      color: #065f46;
    }
    :host-context([data-theme="light"]) .kl-badge[data-tone="gold"] {
      background: rgba(217, 119, 6, 0.14);
      color: #92400e;
    }
    :host-context([data-theme="light"]) .kl-badge[data-tone="danger"] {
      background: rgba(225, 29, 72, 0.12);
      color: #9f1239;
    }
  `],
})
export class BadgeComponent {
  readonly tone = input<BadgeTone>('neutral');
}
