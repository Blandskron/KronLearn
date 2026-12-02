import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { AuthApi } from '../auth.api';
import { RegisterDto, RegisterResponse } from '../models';
import { KlAuthLayoutComponent } from '../../../design-system';

@Component({
  standalone: true,
  selector: 'app-register',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './register.page.html',
  styleUrls: ['./register.page.css'],
  imports: [CommonModule, ReactiveFormsModule, RouterModule, KlAuthLayoutComponent],
  providers: [AuthApi],
})
export class RegisterPage {
  private fb = inject(FormBuilder);
  private api = inject(AuthApi);
  private router = inject(Router);

  loading = signal(false);
  error = signal<string | null>(null);
  success = signal<string | null>(null);
  showPassword = signal(false); // 👈 para alternar visibilidad

  form = this.fb.group({
    username: ['', Validators.required],
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(6)]],
  });

  togglePassword() {
    this.showPassword.set(!this.showPassword());
  }

  submit() {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.loading.set(true);
    this.error.set(null);
    this.success.set(null);

    const dto: RegisterDto = {
      username: this.form.value.username ?? '',
      email: this.form.value.email ?? '',
      password: this.form.value.password ?? '',
    };

    this.api.register(dto).subscribe({
      next: (resp: RegisterResponse) => {
        console.log('✅ Usuario registrado:', resp);
        this.success.set('Cuenta creada con éxito. Redirigiendo...');
        setTimeout(() => this.router.navigate(['/login']), 2000);
      },
      error: (err) => {
        console.error('❌ Error en register:', err);
        this.error.set(err.error?.detail || 'Error al registrar usuario');
        this.loading.set(false);
      },
      complete: () => this.loading.set(false),
    });
  }
}
