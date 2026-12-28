import { isPlatformBrowser } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, OnInit, PLATFORM_ID, signal } from '@angular/core';
import { ActivatedRoute, RouterModule } from '@angular/router';
import { AuthService } from '../../../core/auth/auth.service';
import { KlAuthLayoutComponent, KlButtonComponent } from '../../../design-system';

@Component({
  standalone: true,
  selector: 'app-login',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './login.page.html',
  styleUrls: ['./login-layout.css', './login-ai-panel.css'],
  imports: [RouterModule, KlAuthLayoutComponent, KlButtonComponent],
})
export class LoginPage implements OnInit {
  private readonly platformId = inject(PLATFORM_ID);
  private readonly route = inject(ActivatedRoute);
  private readonly authService = inject(AuthService);

  readonly loading = signal(false);
  readonly formError = signal<string | null>(null);
  readonly canRegister = signal(true);

  async ngOnInit(): Promise<void> {
    if (!isPlatformBrowser(this.platformId)) return;

    const params = this.route.snapshot.queryParamMap;
    const manual = params.get('manual') === '1';
    const reason = params.get('reason');
    const returnUrl = params.get('returnUrl') || '/dashboard';

    if (reason === 'expired') {
      this.formError.set('Tu sesión expiró o fue cerrada. Inicia sesión para continuar.');
    }

    if (!manual && reason !== 'expired') {
      await this.login(returnUrl);
      if (this.loading()) {
        return;
      }
    }

    this.canRegister.set(await this.authService.supportsRegistration());
  }

  async login(returnUrl = '/dashboard'): Promise<void> {
    this.formError.set(null);
    this.loading.set(true);
    try {
      await this.authService.loginWithKroniam(returnUrl);
    } catch (err) {
      this.formError.set(err instanceof Error ? err.message : 'No pudimos iniciar sesión en este momento.');
      this.loading.set(false);
    }
  }

  async register(): Promise<void> {
    this.formError.set(null);
    this.loading.set(true);
    try {
      await this.authService.registerWithKroniam('/dashboard');
    } catch (err) {
      this.formError.set(err instanceof Error ? err.message : 'No pudimos abrir el registro en este momento.');
      this.loading.set(false);
    }
  }
}
