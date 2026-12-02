import { ChangeDetectionStrategy, Component, inject, signal, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { AuthApi } from '../auth.api';
import { UserStore } from '../../../core/state/user.store';
import { LoginDto, LoginResponse } from '../models';
import { tokenStore } from '../../../core/auth/token.store';
import { ToastService } from '../../../shared/services/toast.service';
import { HttpErrorResponse } from '@angular/common/http';
import { StorageUtil } from '../../../utils/storage';
import { KlAuthLayoutComponent } from '../../../design-system';

@Component({
  standalone: true,
  selector: 'app-login',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './login.page.html',
  styleUrls: [
    './login-layout.css',
    './login-ai-panel.css'
  ],
  imports: [CommonModule, ReactiveFormsModule, RouterModule, KlAuthLayoutComponent],
  providers: [AuthApi],
})
export class LoginPage implements OnInit {
  private fb = inject(FormBuilder);
  private api = inject(AuthApi);
  private router = inject(Router);
  private userStore = inject(UserStore);
  private toast = inject(ToastService);

  loading = signal(false);
  showPassword = false;

  form = this.fb.group({
    username: ['', Validators.required],
    password: ['', Validators.required],
  });

  ngOnInit() {
    // 🚫 Limpieza forzada de sesión en cada carga de Login
    const store = tokenStore();
    store.clear();
    this.userStore.clear();
    StorageUtil.clearSession();
    StorageUtil.clearLocal();

    console.log('🧹 Sesión limpiada → esperando login');
  }

  togglePassword() {
    this.showPassword = !this.showPassword;
  }

  submit() {
    if (this.form.invalid) {
      this.toast.info('Por favor completa todos los campos.');
      return;
    }

    this.loading.set(true);

    const dto: LoginDto = {
      username: this.form.value.username ?? '',
      password: this.form.value.password ?? '',
    };

    this.api.login(dto).subscribe({
      next: (resp: LoginResponse) => {
        const store = tokenStore();

        this.userStore.setUser(resp.user);
        store.set({
          accessToken: resp.access_token,
          refreshToken: resp.refresh_token,
        });

        const username = resp.user?.username || resp.user?.email || 'Usuario';
        this.toast.success(`Bienvenido ${username}`);
        this.router.navigateByUrl('/dashboard');
      },
      error: (err: HttpErrorResponse) => {
        console.error('❌ Error en login:', err);

        if (err.status === 401 || err.status === 403) {
          this.toast.error('Credenciales inválidas. Inténtalo nuevamente.');
        } else if (err.status === 0) {
          this.toast.error('No se pudo conectar con el servidor.');
        } else {
          const msg =
            err.error?.detail ||
            err.error?.message ||
            'Error desconocido en el inicio de sesión.';
          this.toast.error(msg);
        }

        this.loading.set(false);
      },
      complete: () => this.loading.set(false),
    });
  }
}
