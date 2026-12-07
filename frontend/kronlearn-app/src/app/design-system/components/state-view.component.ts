import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';
import { KlIconComponent } from '../atoms/kl-icon.component';

export type ViewState = 'loading' | 'empty' | 'error';

/** Estados de carga, vacío y error con la mascota Kroni (tono amable, nunca culpabilizador). */
@Component({
  selector: 'kl-state-view',
  standalone: true,
  imports: [KlIconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="kl-state" [attr.aria-live]="state() === 'error' ? 'assertive' : 'polite'">
      @switch (state()) {
        @case ('loading') {
          <div class="kl-skeleton-group" aria-label="Cargando contenido educativo">
            <div class="kl-skeleton kl-skeleton--title"></div>
            <div class="kl-skeleton kl-skeleton--line"></div>
            <div class="kl-skeleton kl-skeleton--line kl-skeleton--short"></div>
          </div>
        }
        @case ('empty') {
          <div class="kl-state__box">
            <kl-icon class="kl-state__mascot" name="kroni-thinking" category="mascot" [size]="88" />
            <h4 class="kl-state__title">{{ title() || 'Sin contenido aún' }}</h4>
            <p class="kl-state__desc">{{ message() || 'Aún no hay elementos disponibles en esta sección.' }}</p>
          </div>
        }
        @case ('error') {
          <div class="kl-state__box kl-state__box--error" role="alert">
            <kl-icon class="kl-state__mascot" name="kroni-thinking" category="mascot" [size]="88" />
            <h4 class="kl-state__title">{{ title() || 'No pudimos cargar esta vista' }}</h4>
            <p class="kl-state__desc">{{ message() || 'Ocurrió un error al conectar con el servicio.' }}</p>
            @if (retryable()) {
              <button type="button" class="btn btn-secondary" (click)="retry.emit()">Reintentar</button>
            }
          </div>
        }
      }
    </section>
  `,
  styles: [`
    .kl-state { padding: var(--space-4) 0; }
    .kl-skeleton-group { display: grid; gap: var(--space-3); }
    .kl-skeleton {
      height: 16px;
      border-radius: var(--radius-full);
      background: linear-gradient(90deg, var(--bg-surface-elevated) 25%, var(--border-subtle) 50%, var(--bg-surface-elevated) 75%);
      background-size: 200% 100%;
      animation: kl-shimmer 1.4s infinite;
    }
    .kl-skeleton--title { height: 24px; width: 45%; }
    .kl-skeleton--short { width: 65%; }
    .kl-state__box {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: var(--space-2);
      padding: var(--space-8) var(--space-6);
      border-radius: var(--radius-lg);
      border: 2px dashed var(--border-subtle);
      background: var(--bg-surface);
      text-align: center;
    }
    .kl-state__box--error { border-color: var(--status-danger-fill); background: var(--tint-danger); }
    .kl-state__mascot { margin-bottom: var(--space-2); }
    .kl-state__title { margin: 0; font-size: var(--kl-text-lg); font-weight: var(--kl-weight-heavy); }
    .kl-state__desc { margin: 0 0 var(--space-3); max-width: 46ch; color: var(--text-secondary); font-size: var(--kl-text-sm); }
    @keyframes kl-shimmer {
      0% { background-position: 200% 0; }
      100% { background-position: -200% 0; }
    }
  `],
})
export class StateViewComponent {
  readonly state = input.required<ViewState>();
  readonly title = input<string>('');
  readonly message = input<string>('');
  readonly retryable = input<boolean>(true);
  readonly retry = output<void>();
}
