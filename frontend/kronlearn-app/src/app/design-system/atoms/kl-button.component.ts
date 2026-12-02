import { ChangeDetectionStrategy, Component, input } from '@angular/core';

export type KlButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';
export type KlButtonSize = 'sm' | 'md' | 'lg';

@Component({
  selector: 'kl-button',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <button
      [attr.type]="type()"
      [disabled]="disabled() || loading()"
      [attr.aria-busy]="loading() ? 'true' : null"
      class="kl-btn"
      [class]="'kl-btn kl-btn--' + variant() + ' kl-btn--' + size()"
    >
      @if (loading()) {
        <span class="kl-btn__spinner" aria-hidden="true"></span>
      }
      <ng-content />
    </button>
  `,
  styles: [`
    .kl-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: var(--space-2);
      border-radius: var(--kl-btn-radius);
      font-family: var(--font-sans);
      font-weight: 600;
      cursor: pointer;
      border: 1px solid transparent;
      transition: transform var(--transition-fast), box-shadow var(--transition-fast), background-color var(--transition-fast);
    }
    .kl-btn:focus-visible { outline: none; box-shadow: var(--focus-ring); }
    .kl-btn:disabled { opacity: 0.55; cursor: not-allowed; }
    .kl-btn--sm { padding: 6px 12px; font-size: var(--kl-text-sm); }
    .kl-btn--md { padding: var(--kl-btn-py) var(--kl-btn-px); font-size: var(--kl-text-base); }
    .kl-btn--lg { padding: 14px 24px; font-size: var(--kl-text-lg); }
    .kl-btn--primary { background: var(--kl-btn-primary-bg); color: var(--kl-btn-primary-fg); }
    .kl-btn--primary:hover:not(:disabled) { transform: translateY(-1px); box-shadow: var(--shadow-glow); }
    .kl-btn--secondary { background: var(--bg-surface-elevated); color: var(--text-primary); border-color: var(--border-subtle); }
    .kl-btn--ghost { background: transparent; color: var(--text-primary); }
    .kl-btn--danger { background: var(--status-danger); color: #ffffff; }
    .kl-btn__spinner {
      width: 14px; height: 14px; border-radius: 50%;
      border: 2px solid currentColor; border-top-color: transparent;
      animation: kl-spin 0.7s linear infinite;
    }
    @keyframes kl-spin { to { transform: rotate(360deg); } }
  `],
})
export class KlButtonComponent {
  readonly variant = input<KlButtonVariant>('primary');
  readonly size = input<KlButtonSize>('md');
  readonly type = input<'button' | 'submit' | 'reset'>('button');
  readonly disabled = input<boolean>(false);
  readonly loading = input<boolean>(false);
}
