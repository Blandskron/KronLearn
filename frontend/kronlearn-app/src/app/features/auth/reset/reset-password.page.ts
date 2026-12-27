import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterModule } from '@angular/router';
import { KlAuthLayoutComponent } from '../../../design-system';

@Component({
  standalone: true,
  selector: 'app-reset-password',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterModule, KlAuthLayoutComponent],
  template: `
    <kl-auth-layout>
      <section class="kl-reset-card" aria-labelledby="reset-heading">
        <h1 id="reset-heading" class="kl-reset-title">Restablecer contraseña</h1>
        <p class="kl-reset-subtitle">
          El restablecimiento de contraseña se realiza directamente en KronIAM mediante el enlace enviado a tu correo.
        </p>
        <p class="kl-reset-link">
          <a routerLink="/login">Volver al inicio de sesión</a>
        </p>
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
    .kl-reset-link { text-align: center; margin: var(--space-4) 0 0; font-size: 0.92rem; }
    .kl-reset-link a { color: var(--accent-info); font-weight: 600; }
  `],
})
export class ResetPasswordPage {}
