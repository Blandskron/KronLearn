import { isPlatformBrowser } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, OnInit, PLATFORM_ID, signal } from '@angular/core';
import { ActivatedRoute, RouterModule } from '@angular/router';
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
export class RegisterPage implements OnInit {
  private readonly platformId = inject(PLATFORM_ID);
  private readonly route = inject(ActivatedRoute);
  private readonly authService = inject(AuthService);

  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  async ngOnInit(): Promise<void> {
    if (!isPlatformBrowser(this.platformId)) return;

    if (this.route.snapshot.queryParamMap.get('manual') === '1') {
      return;
    }

    await this.register();
  }

  async register(): Promise<void> {
    this.error.set(null);
    this.loading.set(true);
    try {
      await this.authService.registerWithKroniam('/dashboard');
    } catch (err) {
      this.error.set(err instanceof Error ? err.message : 'No pudimos abrir el registro en este momento.');
      this.loading.set(false);
    }
  }
}
