import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/** Tarjeta "chunky": borde de 2px, esquinas amplias y base 3D cuando es interactiva. */
@Component({
  selector: 'kl-bento-card',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <article class="kl-card" [class.kl-card--glass]="glass()" [class.kl-card--interactive]="interactive()">
      @if (title()) {
        <header class="kl-card__header">
          <div>
            <h3 class="kl-card__title">{{ title() }}</h3>
            @if (subtitle()) {
              <p class="kl-card__subtitle">{{ subtitle() }}</p>
            }
          </div>
          <ng-content select="[card-actions]" />
        </header>
      }
      <div class="kl-card__body">
        <ng-content />
      </div>
    </article>
  `,
  styles: [`
    :host { display: block; }
    .kl-card {
      height: 100%;
      background: var(--kl-card-bg);
      border: var(--kl-card-border-width) solid var(--kl-card-border);
      border-radius: var(--kl-card-radius);
      padding: var(--space-6);
      box-shadow: var(--kl-card-shadow);
      transition: transform var(--transition-fast), border-color var(--transition-fast), box-shadow var(--transition-fast);
    }
    .kl-card--glass {
      background: var(--bg-glass);
      backdrop-filter: var(--glass-blur);
    }
    .kl-card--interactive {
      border-bottom-width: 5px;
      cursor: pointer;
    }
    .kl-card--interactive:hover {
      border-color: var(--border-strong);
      background: var(--bg-surface);
    }
    .kl-card--interactive:active { transform: translateY(2px); border-bottom-width: 3px; }
    .kl-card__header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: var(--space-4);
      margin-bottom: var(--space-4);
    }
    .kl-card__title {
      font-size: var(--kl-text-lg);
      font-weight: var(--kl-weight-heavy);
      margin: 0;
      color: var(--text-primary);
    }
    .kl-card__subtitle {
      margin: 4px 0 0;
      font-size: var(--kl-text-sm);
      color: var(--text-muted);
    }
  `],
})
export class BentoCardComponent {
  readonly title = input<string>('');
  readonly subtitle = input<string>('');
  readonly glass = input<boolean>(false);
  readonly interactive = input<boolean>(false);
}
