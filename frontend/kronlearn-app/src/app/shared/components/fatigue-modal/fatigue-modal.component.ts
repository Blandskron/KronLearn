import { Component, inject, Input, OnInit, OnDestroy, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { AuthService } from '../../../core/auth/auth.service';
import { tokenStore } from '../../../core/auth/token.store';

@Component({
  standalone: true,
  selector: 'app-fatigue-modal',
  imports: [CommonModule],
  templateUrl: './fatigue-modal.component.html',
  styleUrls: ['./fatigue-modal.component.css']
})
export class FatigueModalComponent implements OnInit, OnDestroy {
  show = signal(false);
  message = signal<string>('');
  secondsLeft = signal<number>(0);
  private countdownId: any = null;

  private authService = inject(AuthService);

  constructor(private router: Router) {}

  ngOnInit() {
    if (typeof document === 'undefined') return;
    // Escucha evento global del monitor
    document.addEventListener('showFatigueModal', (e: any) => {
      const detail = e.detail;
      this.message.set(detail.message || detail);
      this.secondsLeft.set(detail.break_seconds || 300);
      this.show.set(true);
      this.startCountdown();
    });
  }

  ngOnDestroy() {
    if (this.countdownId) clearInterval(this.countdownId);
  }

  private startCountdown() {
    if (this.countdownId) clearInterval(this.countdownId);
    this.countdownId = setInterval(() => {
      const current = this.secondsLeft();
      if (current > 0) this.secondsLeft.set(current - 1);
      else clearInterval(this.countdownId);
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
