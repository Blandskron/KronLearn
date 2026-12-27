import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { RouterModule } from '@angular/router';
import { AuthService } from '../../../core/auth/auth.service';
import { KlAuthLayoutComponent, KlButtonComponent } from '../../../design-system';

@Component({
  standalone: true,
  selector: 'app-forgot-password',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterModule, KlAuthLayoutComponent, KlButtonComponent],
  template: `
    <kl-auth-layout>
      <section class="kl-reset-card" aria-labelledby="forgot-heading">
        <h1 id="forgot-heading" class="kl-reset-title">Recuperar contraseña</h1>
        <p class="kl-reset-subtitle">
          Tu contraseña se gestiona de forma segura en KronIAM. Abre el acceso de KronIAM y elige la opción de recuperación.
        </p>
        <div class="kl-reset-actions">
          <kl-button variant="primary" [block]="true" (click)="openKroniam()">Ir a KronIAM</kl-button>
          <a routerLink="/login" class="kl-reset-link">Volver al inicio de sesión</a>
        </div>
      </section>
    </kl-auth-layout>
  `,
  styles: [`
    .kl-reset-card {
      width: 100%;
      max-width: 440px;
      margin: 0 auto;
      padding: var(--space-8);
      border-radius: var(--radius-xl);
      background: var(--bg-surface);
      border: 2px solid var(--border-subtle);
      color: var(--text-primary);
    }
    .kl-reset-title { margin: 0 0 var(--space-2); font-family: var(--font-display); font-size: 1.8rem; text-align: center; }
    .kl-reset-subtitle { margin: 0 0 var(--space-5); color: var(--text-secondary); text-align: center; font-size: 0.95rem; }
    .kl-reset-actions { display: flex; flex-direction: column; gap: var(--space-4); align-items: center; }
    .kl-reset-link { color: var(--accent-info); font-weight: 600; font-size: 0.92rem; }
  `],
})
export class ForgotPasswordPage {
  private readonly authService = inject(AuthService);

  openKroniam(): void {
    void this.authService.loginWithKroniam('/dashboard');
  }
}
