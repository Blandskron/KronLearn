import { Injectable, inject } from '@angular/core';
import { CoachingApi, FatigueResponse } from '../../features/coaching/coaching.api';
import { tokenStore } from '../../core/auth/token.store';

/**
 * 🧠 Servicio global de monitoreo de fatiga (COACHING)
 * ------------------------------------------------
 * - Se inicia tras el login del usuario.
 * - Cada 10 minutos (600,000 ms) consulta al backend si se recomienda descanso.
 * - Si COACHING responde `suggest_break: true`, se lanza el evento `showFatigueModal`
 *   para que el front muestre el modal de pausa.
 * - Si el usuario elige continuar, el temporizador se reinicia desde cero.
 */
@Injectable({ providedIn: 'root' })
export class FatigueMonitorService {
  private api = inject(CoachingApi);
  private intervalId: any = null;
  private readonly INTERVAL_MS = 600000; // 10 minutos

  constructor() {
    // Reinicia el contador si el usuario elige "continuar" desde el modal
    if (typeof document !== 'undefined') {
      document.addEventListener('resetFatigueTimer', () => this.resetTimer());
    }
  }

  /** 🟢 Inicia el monitoreo (si no está ya activo) */
  start() {
    if (this.intervalId) return;
    console.log('🧠 COACHING Fatigue monitor iniciado');
    this.intervalId = setInterval(() => this.checkFatigue(), this.INTERVAL_MS);
  }

  /** 🔴 Detiene el monitoreo */
  stop() {
    if (this.intervalId) clearInterval(this.intervalId);
    this.intervalId = null;
  }

  /** ♻️ Reinicia el monitoreo desde cero (cuando el usuario continúa) */
  private resetTimer() {
    console.log('⏱️ COACHING Fatigue timer reiniciado tras continuar');
    this.stop();
    this.start();
  }

  /** 🔍 Obtiene el ID del usuario actual desde el token JWT */
  private getUserId(): string {
    const token = tokenStore().accessToken();
    if (!token) return 'me';
    try {
      const payload = JSON.parse(atob(token.split('.')[1]));
      return payload.sub || payload.user_id || 'me';
    } catch {
      return 'me';
    }
  }

  /** 🚨 Verifica señales de fatiga con el backend */
  private checkFatigue() {
    const userId = this.getUserId();
    if (!userId || userId === 'me') return;

    const payload = {
      user_ref: userId,
      language: 'es',
      signals: {
        activity_markers: ['auto-check'],
        time_elapsed_secs: 600, // 10 minutos
      },
    };

    this.api.fatigue(payload).subscribe({
      next: (res: FatigueResponse) => {
        if (res.suggest_break) {
          console.log('😴 COACHING sugiere descanso:', res.coaching_snippet);
          const event = new CustomEvent('showFatigueModal', {
            detail: res, // enviamos todo el objeto para usar break_seconds también
          });
          document.dispatchEvent(event);
        }
      },
      error: (err) => console.warn('⚠️ COACHING Fatigue error:', err),
    });
  }
}
