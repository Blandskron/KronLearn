import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { KlIconComponent } from '../atoms/kl-icon.component';

export type KroniMood = 'welcome' | 'thinking' | 'celebrating';

/** Kroni con un globo de diálogo: bienvenida, pistas y celebraciones. */
@Component({
  selector: 'kl-mascot-bubble',
  standalone: true,
  imports: [KlIconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="kl-mascot" [class.kl-mascot--compact]="compact()">
      <kl-icon class="kl-mascot__img" [name]="'kroni-' + mood()" category="mascot" [size]="compact() ? 64 : 96" />
      <div class="kl-mascot__bubble">
        <ng-content />
      </div>
    </div>
  `,
  styles: [`
    .kl-mascot { display: flex; align-items: center; gap: var(--space-4); }
    .kl-mascot__img { flex-shrink: 0; }
    .kl-mascot__bubble {
      position: relative;
      flex: 1;
      min-width: 0;
      padding: var(--space-4) var(--space-5);
      border: 2px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      background: var(--bg-surface);
      color: var(--text-primary);
      font-weight: var(--kl-weight-bold);
    }
    .kl-mascot__bubble::before {
      content: '';
      position: absolute;
      left: -9px;
      top: 50%;
      width: 14px;
      height: 14px;
      background: var(--bg-surface);
      border-left: 2px solid var(--border-subtle);
      border-bottom: 2px solid var(--border-subtle);
      transform: translateY(-50%) rotate(45deg);
    }
    .kl-mascot--compact .kl-mascot__bubble { padding: var(--space-3) var(--space-4); font-size: var(--kl-text-sm); }
    @media (max-width: 520px) {
      .kl-mascot { gap: var(--space-3); align-items: flex-start; }
      .kl-mascot__img { width: 56px; }
      :host ::ng-deep .kl-mascot__img img { width: 56px; height: auto; }
      .kl-mascot__bubble::before { top: 28px; }
    }
  `],
})
export class KlMascotBubbleComponent {
  readonly mood = input<KroniMood>('welcome');
  readonly compact = input<boolean>(false);
}
