import { ChangeDetectionStrategy, Component, input } from '@angular/core';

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
    .kl-card {
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      padding: var(--space-6);
      box-shadow: var(--shadow-soft);
      transition: transform var(--transition-fast), border-color var(--transition-fast);
    }
    .kl-card--glass {
      background: var(--bg-glass);
      backdrop-filter: var(--glass-blur);
    }
    .kl-card--interactive:hover {
      transform: translateY(-2px);
      border-color: var(--border-strong);
    }
    .kl-card__header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: var(--space-4);
      margin-bottom: var(--space-4);
    }
    .kl-card__title {
      font-size: 1.05rem;
      font-weight: 700;
      margin: 0;
      color: var(--text-primary);
    }
    .kl-card__subtitle {
      margin: 4px 0 0;
      font-size: 0.85rem;
      color: var(--text-secondary);
    }
  `],
})
export class BentoCardComponent {
  readonly title = input<string>('');
  readonly subtitle = input<string>('');
  readonly glass = input<boolean>(false);
  readonly interactive = input<boolean>(false);
}
