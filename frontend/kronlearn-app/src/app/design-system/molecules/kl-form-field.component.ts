import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'kl-form-field',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="kl-field" [class.kl-field--invalid]="!!error()">
      @if (label()) {
        <label class="kl-field__label" [attr.for]="forId()">
          {{ label() }}
          @if (required()) {
            <span class="kl-field__req" aria-hidden="true">*</span>
          }
        </label>
      }
      <ng-content />
      @if (hint() && !error()) {
        <p class="kl-field__hint">{{ hint() }}</p>
      }
      @if (error()) {
        <p class="kl-field__error" role="alert" aria-live="polite">{{ error() }}</p>
      }
    </div>
  `,
  styles: [`
    .kl-field { display: flex; flex-direction: column; gap: 6px; width: 100%; }
    .kl-field__label { font-size: var(--kl-text-sm); font-weight: var(--kl-weight-heavy); color: var(--text-primary); }
    .kl-field__req { color: var(--status-danger-text); margin-left: 2px; }
    .kl-field__hint { margin: 0; font-size: var(--kl-text-xs); color: var(--text-muted); }
    .kl-field__error { margin: 0; font-size: var(--kl-text-xs); color: var(--status-danger-text); font-weight: var(--kl-weight-heavy); }
    .kl-field--invalid ::ng-deep :is(input, select, textarea) { border-color: var(--status-danger-fill); background: var(--tint-danger); }
  `],
})
export class KlFormFieldComponent {
  readonly label = input<string>('');
  readonly forId = input<string>('');
  readonly hint = input<string>('');
  readonly error = input<string | null>(null);
  readonly required = input<boolean>(false);
}
