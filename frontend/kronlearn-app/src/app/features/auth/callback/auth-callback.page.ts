import { isPlatformBrowser } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, OnInit, PLATFORM_ID, signal } from '@angular/core';
import { Router, RouterModule } from '@angular/router';
import { KroniamService, OidcInteractionRequiredError } from '../../../core/auth/kroniam.service';
import { KlAuthLayoutComponent, StateViewComponent } from '../../../design-system';

@Component({
  standalone: true,
  selector: 'app-auth-callback',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterModule, KlAuthLayoutComponent, StateViewComponent],
  template: `
    <kl-auth-layout>
      <section class="kl-callback-card" aria-labelledby="callback-heading">
        <h1 id="callback-heading" class="kl-callback-title">Verificando sesión</h1>
        @if (error()) {
          <kl-state-view
            state="error"
            title="No pudimos completar el inicio de sesión"
            [message]="error()!"
            [retryable]="true"
            (retry)="retryLogin()"
          />
        } @else {
          <kl-state-view
            state="loading"
            title="Autenticando tu cuenta..."
            message="Validando la respuesta OpenID Connect con KronIAM."
          />
        }
      </section>
    </kl-auth-layout>
  `,
  styles: [`
    .kl-callback-card {
      width: 100%;
      max-width: 480px;
      margin: 0 auto;
      padding: var(--space-8);
      border-radius: var(--radius-xl);
      background: var(--bg-surface);
      border: 2px solid var(--border-subtle);
      color: var(--text-primary);
    }
    .kl-callback-title {
      margin: 0 0 var(--space-4);
      font-family: var(--font-display);
      font-size: 1.6rem;
      text-align: center;
    }
  `],
})
export class AuthCallbackPage implements OnInit {
  private readonly platformId = inject(PLATFORM_ID);
  private readonly kroniam = inject(KroniamService);
  private readonly router = inject(Router);

  readonly error = signal<string | null>(null);

  async ngOnInit(): Promise<void> {
    if (!isPlatformBrowser(this.platformId)) return;

    const params = new URLSearchParams(window.location.search);
    window.history.replaceState(null, '', window.location.pathname);

    try {
      const { returnUrl } = await this.kroniam.handleCallback(params);
      await this.router.navigateByUrl(returnUrl);
    } catch (err) {
      if (err instanceof OidcInteractionRequiredError) {
        await this.router.navigateByUrl('/login');
        return;
      }
      const message = err instanceof Error ? err.message : 'Error inesperado al validar la sesión.';
      this.error.set(message);
    }
  }

  retryLogin(): void {
    void this.router.navigateByUrl('/login');
  }
}
