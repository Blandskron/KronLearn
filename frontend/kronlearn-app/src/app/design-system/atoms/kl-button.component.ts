import { ChangeDetectionStrategy, Component, input } from '@angular/core';

export type KlButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'info' | 'ai';
export type KlButtonSize = 'sm' | 'md' | 'lg';

/**
 * Botón táctil 3D: color sólido con un "labio" inferior que se hunde al pulsar.
 * Cada variante declara fondo, texto y labio con tokens semánticos (AA en ambos temas).
 */
@Component({
  selector: 'kl-button',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[class.kl-btn-host--block]': 'block()' },
  template: `
    <button
      [attr.type]="type()"
      [disabled]="disabled() || loading()"
      [attr.aria-busy]="loading() ? 'true' : null"
      [class]="'kl-btn kl-btn--' + variant() + ' kl-btn--' + size()"
    >
      @if (loading()) {
        <span class="kl-btn__spinner" aria-hidden="true"></span>
      }
      <ng-content />
    </button>
  `,
  styles: [`
    :host { display: inline-flex; }
    :host(.kl-btn-host--block) { display: flex; width: 100%; }
    :host(.kl-btn-host--block) .kl-btn { width: 100%; }
    .kl-btn {
      --_bg: var(--bg-surface);
      --_fg: var(--text-primary);
      --_lip: var(--border-subtle);
      --_border: transparent;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: var(--space-2);
      margin: 0 0 var(--kl-btn-lip);
      border-radius: var(--kl-btn-radius);
      font-family: var(--font-sans);
      font-weight: var(--kl-btn-font-weight);
      letter-spacing: var(--kl-btn-letter-spacing);
      line-height: 1.2;
      cursor: pointer;
      background: var(--_bg);
      color: var(--_fg);
      border: 2px solid var(--_border);
      box-shadow: 0 var(--kl-btn-lip) 0 var(--_lip);
      transition: transform var(--transition-fast), box-shadow var(--transition-fast), filter var(--transition-fast), background-color var(--transition-fast);
    }
    .kl-btn:hover:not(:disabled) { filter: brightness(1.05); }
    .kl-btn:active:not(:disabled) { transform: translateY(var(--kl-btn-lip)); box-shadow: 0 0 0 var(--_lip); }
    .kl-btn:focus-visible { outline: 3px solid var(--focus-color); outline-offset: 3px; }
    .kl-btn:disabled {
      cursor: not-allowed;
      --_bg: var(--bg-surface-elevated);
      --_fg: var(--text-muted);
      --_lip: var(--border-subtle);
      --_border: var(--border-subtle);
      filter: none;
    }
    .kl-btn--sm { min-height: 36px; padding: 6px 14px; font-size: var(--kl-text-xs); }
    .kl-btn--md { min-height: var(--kl-btn-height); padding: var(--kl-btn-py) var(--kl-btn-px); font-size: var(--kl-text-sm); }
    .kl-btn--lg { min-height: 56px; padding: 14px 28px; font-size: var(--kl-text-base); }
    .kl-btn--primary { --_bg: var(--kl-btn-primary-bg); --_fg: var(--kl-btn-primary-fg); --_lip: var(--kl-btn-primary-lip); }
    .kl-btn--secondary { --_bg: var(--bg-surface); --_fg: var(--text-primary); --_lip: var(--border-subtle); --_border: var(--border-subtle); }
    .kl-btn--secondary:hover:not(:disabled) { --_bg: var(--bg-surface-elevated); filter: none; }
    .kl-btn--info { --_bg: var(--accent-info-solid); --_fg: var(--accent-info-fg); --_lip: var(--accent-info-lip); }
    .kl-btn--ai { --_bg: var(--accent-ai-solid); --_fg: var(--accent-ai-fg); --_lip: var(--kl-purple-700); }
    .kl-btn--danger { --_bg: var(--status-danger); --_fg: var(--status-danger-fg); --_lip: var(--kl-red-800); }
    .kl-btn--ghost { --_bg: transparent; --_fg: var(--accent-info); --_lip: transparent; box-shadow: none; }
    .kl-btn--ghost:hover:not(:disabled) { --_bg: var(--tint-info); filter: none; }
    .kl-btn__spinner {
      width: 16px; height: 16px; border-radius: 50%;
      border: 3px solid currentColor; border-top-color: transparent;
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
  /** Ocupa todo el ancho disponible (CTA de pie de lección, formularios móviles). */
  readonly block = input<boolean>(false);
}
