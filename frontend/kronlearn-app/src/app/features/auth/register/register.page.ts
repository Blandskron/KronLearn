import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterModule } from '@angular/router';
import { AuthService } from '../../../core/auth/auth.service';
import { KlAuthLayoutComponent, KlButtonComponent } from '../../../design-system';

@Component({
  standalone: true,
  selector: 'app-register',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './register.page.html',
  styleUrls: ['./register.page.css'],
  imports: [RouterModule, KlAuthLayoutComponent, KlButtonComponent],
})
export class RegisterPage {
  private readonly authService = inject(AuthService);

  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  async registerWithKroniam(): Promise<void> {
    this.error.set(null);
    this.loading.set(true);
    try {
      await this.authService.registerWithKroniam('/dashboard');
    } catch (err) {
      this.error.set(err instanceof Error ? err.message : 'No pudimos conectar con KronIAM.');
      this.loading.set(false);
    }
  }
}
