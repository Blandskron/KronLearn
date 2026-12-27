import { ChangeDetectionStrategy, Component, inject, OnInit, OnDestroy, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { AuthService } from '../../../core/auth/auth.service';
import { FatigueResponse } from '../../../features/coaching/coaching.api';

type FatigueEventDetail = (Partial<FatigueResponse> & { message?: string }) | string;

@Component({
  standalone: true,
  selector: 'app-fatigue-modal',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule],
  templateUrl: './fatigue-modal.component.html',
  styleUrls: ['./fatigue-modal.component.css']
})
export class FatigueModalComponent implements OnInit, OnDestroy {
  show = signal(false);
  message = signal<string>('');
  secondsLeft = signal<number>(0);
  private countdownId: ReturnType<typeof setInterval> | null = null;

  private authService = inject(AuthService);

  private readonly handleShowFatigueModal = (event: Event): void => {
    const detail = (event as CustomEvent<FatigueEventDetail>).detail;
    if (typeof detail === 'string') {
      this.message.set(detail);
      this.secondsLeft.set(300);
    } else if (detail && typeof detail === 'object') {
      this.message.set(detail.message || detail.coaching_snippet || '');
      this.secondsLeft.set(detail.break_seconds || 300);
    }
    this.show.set(true);
    this.startCountdown();
  };

  ngOnInit() {
    if (typeof document === 'undefined') return;
    document.addEventListener('showFatigueModal', this.handleShowFatigueModal);
  }

  ngOnDestroy() {
    if (typeof document !== 'undefined') {
      document.removeEventListener('showFatigueModal', this.handleShowFatigueModal);
    }
    if (this.countdownId) clearInterval(this.countdownId);
  }

  private startCountdown() {
    if (this.countdownId) clearInterval(this.countdownId);
    this.countdownId = setInterval(() => {
      const current = this.secondsLeft();
      if (current > 0) this.secondsLeft.set(current - 1);
      else if (this.countdownId) {
        clearInterval(this.countdownId);
        this.countdownId = null;
      }
    }, 1000);
  }

  /** Formatea segundos → mm:ss */
  formatTime(total: number): string {
    const m = Math.floor(total / 60).toString().padStart(2, '0');
    const s = (total % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  }

  /** Cerrar sesión */
  logout() {
    this.show.set(false);
    this.authService.logout().subscribe();
  }

  /** Continuar sin descanso */
  continue() {
    this.show.set(false);
    document.dispatchEvent(new Event('resetFatigueTimer'));
  }
}
