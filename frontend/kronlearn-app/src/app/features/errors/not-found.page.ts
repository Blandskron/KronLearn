import { isPlatformBrowser } from '@angular/common';
import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, PLATFORM_ID, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { tokenStore } from '../../core/auth/token.store';
import { KlIconComponent } from '../../design-system';

@Component({
  standalone: true,
  selector: 'app-not-found',
  imports: [KlIconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './not-found.page.html',
  styleUrls: ['./not-found.page.css'],
})
export class NotFoundPage implements OnInit {
  readonly router = inject(Router);
  private readonly platformId = inject(PLATFORM_ID);
  private readonly destroyRef = inject(DestroyRef);

  readonly countdownSignal = signal(5);
  private intervalId: ReturnType<typeof setInterval> | null = null;

  get countdown(): number {
    return this.countdownSignal();
  }

  private get targetRoute(): string {
    return tokenStore().accessToken() ? '/dashboard' : '/login';
  }

  constructor() {
    this.destroyRef.onDestroy(() => {
      if (this.intervalId) {
        clearInterval(this.intervalId);
      }
    });
  }

  ngOnInit(): void {
    if (!isPlatformBrowser(this.platformId)) {
      return;
    }

    this.intervalId = setInterval(() => {
      const next = this.countdownSignal() - 1;
      this.countdownSignal.set(next);
      if (next <= 0) {
        if (this.intervalId) {
          clearInterval(this.intervalId);
          this.intervalId = null;
        }
        void this.router.navigateByUrl(this.targetRoute);
      }
    }, 1000);
  }

  goToLogin(): void {
    if (this.intervalId) {
      clearInterval(this.intervalId);
      this.intervalId = null;
    }
    void this.router.navigateByUrl(this.targetRoute);
  }
}
