import { ChangeDetectionStrategy, Component, inject, OnInit, signal } from '@angular/core';
import { RouterModule } from '@angular/router';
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
  private readonly authService = inject(AuthService);

  readonly loading = signal(false);
  readonly formError = signal<string | null>(null);
  readonly canRegister = signal(true);

  async ngOnInit(): Promise<void> {
    this.canRegister.set(await this.authService.supportsRegistration());
  }

  async loginWithKroniam(): Promise<void> {
    this.formError.set(null);
    this.loading.set(true);
    try {
      await this.authService.loginWithKroniam('/dashboard');
    } catch (err) {
      this.formError.set(err instanceof Error ? err.message : 'No pudimos conectar con KronIAM.');
      this.loading.set(false);
    }
  }

  async registerWithKroniam(): Promise<void> {
    this.formError.set(null);
    this.loading.set(true);
    try {
      await this.authService.registerWithKroniam('/dashboard');
    } catch (err) {
      this.formError.set(err instanceof Error ? err.message : 'No pudimos abrir el registro en KronIAM.');
      this.loading.set(false);
    }
  }
}
