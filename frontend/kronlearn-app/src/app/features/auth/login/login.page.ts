import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { AuthService } from '../../../core/auth/auth.service';
import { KlAuthLayoutComponent } from '../../../design-system';
import { ToastService } from '../../../shared/services/toast.service';
import { LoginDto, LoginResponse } from '../models';

@Component({
  standalone: true,
  selector: 'app-login',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './login.page.html',
  styleUrls: ['./login-layout.css', './login-ai-panel.css'],
  imports: [ReactiveFormsModule, RouterModule, KlAuthLayoutComponent],
})
export class LoginPage {
  private readonly fb = inject(FormBuilder);
  private readonly authService = inject(AuthService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);
  private readonly destroyRef = inject(DestroyRef);

  readonly loading = signal(false);
  readonly showPassword = signal(false);
  readonly formError = signal<string | null>(null);

  readonly form = this.fb.group({
    username: ['', [Validators.required]],
    password: ['', [Validators.required]],
  });

  togglePassword(): void {
    this.showPassword.update((v) => !v);
  }

  submit(): void {
    this.formError.set(null);

    if (this.form.invalid) {
      this.form.markAllAsTouched();
      this.formError.set('Completa tu usuario y contraseña para continuar.');
      return;
    }

    this.loading.set(true);

    const dto: LoginDto = {
      username: (this.form.value.username ?? '').trim(),
      password: this.form.value.password ?? '',
    };

    this.authService
      .login(dto)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (resp: LoginResponse) => {
          const username = resp.user?.username || resp.user?.email || 'Usuario';
          this.toast.success(`Bienvenido ${username}`);
          this.loading.set(false);
          void this.router.navigateByUrl('/dashboard');
        },
        error: (err: HttpErrorResponse) => {
          let msg = 'Error desconocido en el inicio de sesión.';
          if (err.status === 401 || err.status === 403) {
            msg = 'Credenciales inválidas. Verifica tu usuario y contraseña.';
          } else if (err.status === 429) {
            msg = 'Demasiados intentos fallidos. Espera un momento e inténtalo nuevamente.';
          } else if (err.status === 0) {
            msg = 'No se pudo conectar con el servidor.';
          } else if (typeof err.error?.detail === 'string') {
            msg = err.error.detail;
          } else if (typeof err.error?.message === 'string') {
            msg = err.error.message;
          }

          this.formError.set(msg);
          this.toast.error(msg);
          this.loading.set(false);
        },
      });
  }
}
