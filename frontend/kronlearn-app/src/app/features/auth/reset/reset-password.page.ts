import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { AuthService } from '../../../core/auth/auth.service';
import { KlAuthLayoutComponent } from '../../../design-system';

@Component({
  standalone: true,
  selector: 'app-reset-password',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReactiveFormsModule, RouterModule, KlAuthLayoutComponent],
  template: `
    <kl-auth-layout>
      <section class="kl-reset-card" aria-labelledby="reset-heading">
        <h1 id="reset-heading" class="kl-reset-title">Restablecer contraseña</h1>
        <p class="kl-reset-subtitle">Define una nueva contraseña segura para tu cuenta.</p>

        @if (statusMessage()) {
          <div class="kl-reset-status" role="status" aria-live="polite">{{ statusMessage() }}</div>
        }
        @if (errorMessage()) {
          <div class="kl-reset-error" role="alert" aria-live="assertive">{{ errorMessage() }}</div>
        }

        <form [formGroup]="form" (ngSubmit)="submit()" class="kl-reset-form" novalidate>
          <div class="kl-field">
            <label for="reset-password">Nueva contraseña</label>
            <input
              id="reset-password"
              type="password"
              formControlName="new_password"
              autocomplete="new-password"
              placeholder="Mínimo 8 caracteres"
              [attr.aria-invalid]="form.get('new_password')?.invalid && form.get('new_password')?.touched ? 'true' : null"
            />
            @if (form.get('new_password')?.invalid && form.get('new_password')?.touched) {
              <p class="kl-field-err" role="alert">La contraseña debe tener al menos 8 caracteres.</p>
            }
          </div>

          <button type="submit" class="kl-submit" [disabled]="loading()" [attr.aria-busy]="loading()">
            {{ loading() ? 'Guardando...' : 'Actualizar contraseña' }}
          </button>
        </form>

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
      background: var(--bg-glass);
      border: 1px solid var(--border-subtle);
      box-shadow: var(--shadow-soft);
      color: var(--text-primary);
    }
    .kl-reset-title { margin: 0 0 var(--space-2); font-family: var(--font-display); font-size: 1.8rem; text-align: center; }
    .kl-reset-subtitle { margin: 0 0 var(--space-5); color: var(--text-secondary); text-align: center; font-size: 0.95rem; }
    .kl-reset-form { display: flex; flex-direction: column; gap: var(--space-4); }
    .kl-field { display: flex; flex-direction: column; gap: var(--space-2); }
    .kl-field label { font-size: 0.9rem; font-weight: 600; }
    .kl-field input {
      width: 100%;
      box-sizing: border-box;
      padding: 0.85rem 1rem;
      border-radius: var(--radius-md);
      border: 1px solid var(--border-subtle);
      background: var(--bg-surface-elevated);
      color: var(--text-primary);
      font-size: 1rem;
    }
    .kl-field-err { margin: 0; color: var(--danger-rose); font-size: 0.85rem; }
    .kl-submit {
      min-height: 46px;
      border: none;
      border-radius: var(--radius-md);
      background: var(--brand-gradient);
      color: var(--accent-primary-fg);
      font-weight: 700;
      font-size: 1rem;
      cursor: pointer;
    }
    .kl-submit:disabled { opacity: 0.6; cursor: not-allowed; }
    .kl-reset-status {
      padding: var(--space-3);
      margin-bottom: var(--space-4);
      border-radius: var(--radius-md);
      border: 1px solid var(--mastery-emerald);
      font-size: 0.9rem;
    }
    .kl-reset-error {
      padding: var(--space-3);
      margin-bottom: var(--space-4);
      border-radius: var(--radius-md);
      border: 1px solid var(--danger-rose);
      font-size: 0.9rem;
    }
    .kl-reset-link { text-align: center; margin: var(--space-5) 0 0; font-size: 0.92rem; }
    .kl-reset-link a { color: var(--kron-indigo); font-weight: 600; }
  `],
})
export class ResetPasswordPage {
  private readonly fb = inject(FormBuilder);
  private readonly authService = inject(AuthService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);

  readonly loading = signal(false);
  readonly statusMessage = signal<string | null>(null);
  readonly errorMessage = signal<string | null>(null);

  readonly form = this.fb.group({
    new_password: ['', [Validators.required, Validators.minLength(8)]],
  });

  submit(): void {
    this.statusMessage.set(null);
    this.errorMessage.set(null);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    const uid = this.route.snapshot.queryParamMap.get('uid') ?? '';
    const token = this.route.snapshot.queryParamMap.get('token') ?? '';
    if (!uid || !token) {
      this.errorMessage.set('El enlace de restablecimiento está incompleto o es inválido.');
      return;
    }

    this.loading.set(true);
    this.authService
      .confirmPasswordReset({
        uid,
        token,
        new_password: this.form.value.new_password ?? '',
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (resp) => {
          this.statusMessage.set(resp.detail);
          this.loading.set(false);
          setTimeout(() => void this.router.navigateByUrl('/login'), 1500);
        },
        error: (err: HttpErrorResponse) => {
          const msg =
            (typeof err.error?.detail === 'string' && err.error.detail) ||
            (Array.isArray(err.error?.new_password) && String(err.error.new_password[0])) ||
            'No pudimos restablecer la contraseña. Solicita un nuevo enlace.';
          this.errorMessage.set(msg);
          this.loading.set(false);
        },
      });
  }
}
