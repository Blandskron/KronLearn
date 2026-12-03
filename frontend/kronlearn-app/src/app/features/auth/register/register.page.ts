import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { AbstractControl, FormBuilder, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { AuthService } from '../../../core/auth/auth.service';
import { KlAuthLayoutComponent } from '../../../design-system';
import { RegisterDto } from '../models';

function passwordsMatchValidator(group: AbstractControl): ValidationErrors | null {
  const pass = group.get('password')?.value ?? '';
  const confirm = group.get('confirmPassword')?.value ?? '';
  if (confirm && pass !== confirm) {
    return { passwordMismatch: true };
  }
  return null;
}

function extractRegisterError(err: HttpErrorResponse): string {
  if (err.status === 0) {
    return 'No se pudo conectar con el servidor.';
  }
  if (err.status === 429) {
    return 'Demasiados intentos de registro. Intenta nuevamente en unos minutos.';
  }
  const body = err.error;
  if (body && typeof body === 'object') {
    if (typeof body.detail === 'string') return body.detail;
    const fieldMessages: string[] = [];
    for (const key of ['username', 'email', 'password', 'non_field_errors']) {
      const val = body[key];
      if (Array.isArray(val) && val.length > 0) {
        fieldMessages.push(String(val[0]));
      } else if (typeof val === 'string') {
        fieldMessages.push(val);
      }
    }
    if (fieldMessages.length > 0) {
      return fieldMessages.join(' ');
    }
  }
  return 'No pudimos completar el registro. Verifica los datos ingresados.';
}

@Component({
  standalone: true,
  selector: 'app-register',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './register.page.html',
  styleUrls: ['./register.page.css'],
  imports: [ReactiveFormsModule, RouterModule, KlAuthLayoutComponent],
})
export class RegisterPage {
  private readonly fb = inject(FormBuilder);
  private readonly authService = inject(AuthService);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);

  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly success = signal<string | null>(null);
  readonly showPassword = signal(false);

  readonly form = this.fb.group(
    {
      username: ['', [Validators.required, Validators.minLength(3)]],
      email: ['', [Validators.required, Validators.email]],
      password: ['', [Validators.required, Validators.minLength(8)]],
      confirmPassword: ['', [Validators.required]],
      acceptPrivacy: [false, [Validators.requiredTrue]],
    },
    { validators: passwordsMatchValidator }
  );

  private redirectTimer: ReturnType<typeof setTimeout> | null = null;

  constructor() {
    this.destroyRef.onDestroy(() => {
      if (this.redirectTimer) {
        clearTimeout(this.redirectTimer);
      }
    });
  }

  get passwordValue(): string {
    return this.form.get('password')?.value ?? '';
  }

  get hasMinLength(): boolean {
    return this.passwordValue.length >= 8;
  }

  get isNotAllNumeric(): boolean {
    return this.passwordValue.length > 0 && !/^\d+$/.test(this.passwordValue);
  }

  togglePassword(): void {
    this.showPassword.update((v) => !v);
  }

  submit(): void {
    this.error.set(null);
    this.success.set(null);

    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.loading.set(true);

    const dto: RegisterDto = {
      username: (this.form.value.username ?? '').trim(),
      email: (this.form.value.email ?? '').trim().toLowerCase(),
      password: this.form.value.password ?? '',
    };

    this.authService
      .register(dto)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.loading.set(false);
          this.success.set('Cuenta creada con éxito. Redirigiendo al inicio de sesión...');
          this.redirectTimer = setTimeout(() => {
            void this.router.navigate(['/login']);
          }, 1500);
        },
        error: (err: HttpErrorResponse) => {
          this.error.set(extractRegisterError(err));
          this.loading.set(false);
        },
      });
  }
}
