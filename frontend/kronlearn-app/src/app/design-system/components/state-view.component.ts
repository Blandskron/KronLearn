import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';

export type ViewState = 'loading' | 'empty' | 'error';

@Component({
  selector: 'kl-state-view',
  standalone: true,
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
            <h4 class="kl-state__title">{{ title() || 'Sin contenido aún' }}</h4>
            <p class="kl-state__desc">{{ message() || 'Aún no hay elementos disponibles en esta sección.' }}</p>
          </div>
        }
        @case ('error') {
          <div class="kl-state__box kl-state__box--error" role="alert">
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
    .kl-state { padding: var(--space-6); }
    .kl-skeleton-group { display: grid; gap: var(--space-3); }
    .kl-skeleton {
      height: 14px;
      border-radius: var(--radius-md);
      background: linear-gradient(90deg, var(--bg-surface-elevated) 25%, rgba(99, 102, 241, 0.16) 50%, var(--bg-surface-elevated) 75%);
      background-size: 200% 100%;
      animation: kl-shimmer 1.4s infinite;
    }
    .kl-skeleton--title { height: 22px; width: 45%; }
    .kl-skeleton--short { width: 65%; }
    .kl-state__box {
      padding: var(--space-6);
      border-radius: var(--radius-lg);
      border: 1px dashed var(--border-subtle);
      text-align: center;
    }
    .kl-state__box--error { border-color: rgba(244, 63, 94, 0.45); }
    .kl-state__title { margin: 0 0 var(--space-2); font-size: 1rem; }
    .kl-state__desc { margin: 0 0 var(--space-4); color: var(--text-secondary); font-size: 0.9rem; }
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
