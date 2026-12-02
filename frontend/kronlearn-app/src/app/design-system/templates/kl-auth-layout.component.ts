import { ChangeDetectionStrategy, Component, inject, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ThemeService } from '../theme.service';

@Component({
  selector: 'kl-auth-layout',
  standalone: true,
  imports: [RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="auth-page-shell">
      <header class="kl-auth-topbar">
        <a routerLink="/" class="kl-auth-brand">KRONLEARN</a>
        <div class="kl-auth-actions">
          <button
            type="button"
            class="btn btn-secondary kl-theme-btn"
            (click)="theme.toggleTheme()"
            [attr.aria-label]="'Cambiar tema, actual: ' + theme.resolvedTheme()"
            [title]="'Tema: ' + theme.resolvedTheme()"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="4" />
              <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
            </svg>
          </button>
          <a [routerLink]="backRoute()" class="btn btn-secondary kl-back-link">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M19 12H5M12 19l-7-7 7-7" />
            </svg>
            <span>{{ backLabel() }}</span>
          </a>
        </div>
      </header>
      <main id="main-content" class="kl-auth-main">
        <ng-content />
      </main>
    </div>
  `,
  styles: [`
    .kl-auth-main {
      flex: 1;
      display: flex;
      justify-content: center;
      align-items: center;
      padding: var(--space-6) var(--space-4);
    }
  `],
})
export class KlAuthLayoutComponent {
  readonly theme = inject(ThemeService);
  readonly backRoute = input<string>('/');
  readonly backLabel = input<string>('Volver al inicio');
}
