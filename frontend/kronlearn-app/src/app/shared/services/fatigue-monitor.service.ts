import { Injectable, NgZone, inject } from '@angular/core';
import { CoachingApi, FatiguePayload, FatigueResponse } from '../../features/coaching/coaching.api';
import { UserStore } from '../../core/state/user.store';

/**
 * Servicio global de monitoreo de fatiga (COACHING).
 * - Se inicia tras autenticar al usuario.
 * - Cada 10 minutos (600,000 ms) consulta al backend si se recomienda descanso.
 * - Si COACHING responde `suggest_break: true`, emite `showFatigueModal`.
 */
@Injectable({ providedIn: 'root' })
export class FatigueMonitorService {
  private readonly api = inject(CoachingApi);
  private readonly userStore = inject(UserStore);
  private readonly ngZone = inject(NgZone);
  private intervalId: ReturnType<typeof setInterval> | null = null;
  private readonly INTERVAL_MS = 600_000; // 10 minutos

  constructor() {
    if (typeof document !== 'undefined') {
      document.addEventListener('resetFatigueTimer', () => this.resetTimer());
    }
  }

  /** Inicia el monitoreo (si no está ya activo) fuera de NgZone para no bloquear isStable. */
  start() {
    if (this.intervalId) return;
    this.ngZone.runOutsideAngular(() => {
      this.intervalId = setInterval(() => {
        this.ngZone.run(() => this.checkFatigue());
      }, this.INTERVAL_MS);
    });
  }

  /** Detiene el monitoreo. */
  stop() {
    if (this.intervalId) clearInterval(this.intervalId);
    this.intervalId = null;
  }

  /** Reinicia el monitoreo desde cero (cuando el usuario continúa). */
  private resetTimer() {
    this.stop();
    this.start();
  }

  /** Obtiene el identificador `sub` del usuario autenticado en UserStore. */
  private getUserId(): string {
    const id = this.userStore.user()?.id;
    return id ? String(id) : '';
  }

  /** Verifica señales de fatiga con el backend. */
  private checkFatigue() {
    const userId = this.getUserId();
    if (!userId) return;

    const payload: FatiguePayload = {
      user_ref: userId,
      language: 'es',
      signals: {
        activity_markers: ['auto-check'],
        time_elapsed_secs: 600,
      },
    };

    this.api.fatigue(payload).subscribe({
      next: (res: FatigueResponse) => {
        if (res.suggest_break && typeof document !== 'undefined') {
          document.dispatchEvent(new CustomEvent('showFatigueModal', { detail: res }));
        }
      },
      error: (err) => console.warn('⚠️ COACHING Fatigue error:', err),
    });
  }
}
