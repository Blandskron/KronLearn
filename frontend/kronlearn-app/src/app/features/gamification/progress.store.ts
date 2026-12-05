// src/app/features/gamification/progress.store.ts
import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { AppEventsService } from '../../core/state/app-events.service';
import { ToastService } from '../../shared/services/toast.service';
import { GamificationApi, PointsBalance, PointsTransaction } from './gamification.api';
import { formatSignedXp, newTransactionsSince, transactionLabel } from './xp';

export type BalanceState = 'idle' | 'loading' | 'ready' | 'error';

/**
 * Estado compartido del saldo de XP (topbar, Mi progreso).
 *
 * - Un error nunca se muestra como "0": `state()` queda en `error` y la vista decide.
 * - Tras `AppEventsService.emitPointsRefresh()` (nivel aprobado, duelo cerrado, actividad completada)
 *   recarga el saldo y, si cambió, anuncia los movimientos nuevos con su monto y motivo reales,
 *   leídos del historial del ledger (no de una resta de saldos ni del reloj del cliente).
 */
@Injectable({ providedIn: 'root' })
export class ProgressStore {
  private readonly api = inject(GamificationApi);
  private readonly toast = inject(ToastService);
  private readonly destroyRef = inject(DestroyRef);

  private readonly _balance = signal<PointsBalance | null>(null);
  private readonly _state = signal<BalanceState>('idle');
  /** Incrementa con cada cambio confirmado de saldo: las vistas lo usan para recargar historial e insignias. */
  private readonly _revision = signal(0);

  readonly balance = this._balance.asReadonly();
  readonly state = this._state.asReadonly();
  readonly revision = this._revision.asReadonly();
  readonly totalXp = computed(() => this._balance()?.total_points ?? null);

  constructor() {
    inject(AppEventsService)
      .pointsUpdated$.pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.refresh({ announce: true }));
  }

  /** Carga inicial (sin avisos). Idempotente si ya hay datos. */
  ensureLoaded(): void {
    if (this._state() === 'idle' || this._state() === 'error') {
      this.refresh();
    }
  }

  refresh(options: { announce?: boolean } = {}): void {
    const previous = this._balance();
    if (!previous) {
      this._state.set('loading');
    }
    this.api
      .balance()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (balance) => {
          this._balance.set(balance);
          this._state.set('ready');
          if (previous && previous.total_points !== balance.total_points) {
            this._revision.update((r) => r + 1);
            if (options.announce) {
              this.announce(previous, balance);
            }
          }
        },
        error: () => {
          // Se conserva el último saldo conocido; sin él, la vista muestra el estado de error.
          if (!previous) {
            this._state.set('error');
          }
        },
      });
  }

  private announce(previous: PointsBalance, current: PointsBalance): void {
    const tierUp = current.tier.level > previous.tier.level ? ` · ¡Nuevo rango: ${current.tier.name}!` : '';
    this.api
      .history(5, 0)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (page) => {
          const fresh = newTransactionsSince(previous.total_points, page.items);
          this.toastFor(fresh, current.total_points - previous.total_points, tierUp);
        },
        error: () => this.toastFor(null, current.total_points - previous.total_points, tierUp),
      });
  }

  private toastFor(fresh: PointsTransaction[] | null, totalDelta: number, suffix: string): void {
    const delta = fresh ? fresh.reduce((sum, tx) => sum + tx.delta, 0) : totalDelta;
    if (delta === 0) {
      return;
    }
    let reason = '';
    if (fresh?.length === 1) {
      reason = ` · ${transactionLabel(fresh[0])}`;
    } else if (fresh && fresh.length > 1) {
      reason = ` · ${transactionLabel(fresh[0])} y ${fresh.length - 1} más`;
    }
    const message = `${formatSignedXp(delta)}${reason}${suffix}`;
    if (delta > 0) {
      this.toast.success(message);
    } else {
      this.toast.info(message);
    }
  }
}
