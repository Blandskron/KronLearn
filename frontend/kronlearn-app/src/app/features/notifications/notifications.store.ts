import { DOCUMENT, isPlatformBrowser } from '@angular/common';
import { DestroyRef, Injectable, NgZone, PLATFORM_ID, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Observable, catchError, delay, filter, fromEvent, interval, map, of, shareReplay, tap, throwError } from 'rxjs';

import { AppEventsService } from '../../core/state/app-events.service';
import { ToastService } from '../../shared/services/toast.service';
import { Notification } from './models';
import { NotificationsApi } from './notifications.api';

export type NotificationsLoadState = 'idle' | 'loading' | 'ready' | 'error';

/** Cada cuánto se consulta el conteo de no leídas con la pestaña visible. */
export const NOTIFICATIONS_POLL_MS = 60_000;
/** Avisos que muestra el panel de la campana. */
export const RECENT_LIMIT = 10;

/**
 * Estado compartido de los avisos (campana del topbar y bandeja).
 *
 * - `unreadCount()` viene de `GET /me/unread-count`: es el total real, no los de una página. `null` mientras
 *   no se conoce; un error conserva el último valor (nunca muestra 0 por un fallo).
 * - El conteo se consulta cada minuto solo con la pestaña visible y al volver a ella; también tras un cambio
 *   de XP (las insignias llegan después del commit de gamificación).
 * - Marcar leído es optimista: el contador y la lista cambian al instante y se revierten si el servicio falla.
 * - `arrivals()` aumenta cuando llegan avisos nuevos, para que la bandeja abierta se recargue.
 */
@Injectable({ providedIn: 'root' })
export class NotificationsStore {
  private readonly api = inject(NotificationsApi);
  private readonly toast = inject(ToastService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly document = inject(DOCUMENT);
  private readonly ngZone = inject(NgZone);
  private readonly isBrowser = isPlatformBrowser(inject(PLATFORM_ID));

  private readonly _unreadCount = signal<number | null>(null);
  private readonly _recent = signal<Notification[]>([]);
  private readonly _recentState = signal<NotificationsLoadState>('idle');
  private readonly _arrivals = signal(0);
  private started = false;

  readonly unreadCount = this._unreadCount.asReadonly();
  readonly recent = this._recent.asReadonly();
  readonly recentState = this._recentState.asReadonly();
  readonly arrivals = this._arrivals.asReadonly();

  constructor() {
    const events = inject(AppEventsService);
    events.pointsUpdated$
      .pipe(delay(1500), takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.refreshCount());
    events.notificationsUpdated$.pipe(takeUntilDestroyed(this.destroyRef)).subscribe(() => this.refreshCount());
  }

  /** Inicia el conteo y su consulta periódica. Idempotente; no hace nada en el servidor (SSR). */
  start(): void {
    if (this.started || !this.isBrowser) return;
    this.started = true;
    this.refreshCount();
    const visible = () => this.document.visibilityState === 'visible';
    this.ngZone.runOutsideAngular(() => {
      interval(NOTIFICATIONS_POLL_MS)
        .pipe(filter(visible), takeUntilDestroyed(this.destroyRef))
        .subscribe(() => this.ngZone.run(() => this.refreshCount()));
      fromEvent(this.document, 'visibilitychange')
        .pipe(filter(visible), takeUntilDestroyed(this.destroyRef))
        .subscribe(() => this.ngZone.run(() => this.refreshCount()));
    });
  }

  refreshCount(): void {
    this.api
      .unreadCount()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({ next: ({ unread_count }) => this.applyCount(unread_count), error: () => undefined });
  }

  /** Últimos avisos para el panel. Conserva la lista anterior si un refresco falla. */
  loadRecent(): void {
    if (this._recent().length === 0) this._recentState.set('loading');
    this.api
      .mine({ limit: RECENT_LIMIT })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (page) => {
          this._recent.set(page.items);
          this._recentState.set('ready');
          this.applyCount(page.unread_count, { reloadRecent: false });
        },
        error: () => {
          if (this._recent().length === 0) this._recentState.set('error');
        },
      });
  }

  /**
   * Marca un aviso como leído (optimista). La petición se hace aunque nadie se suscriba; el observable
   * devuelto entrega el aviso guardado o el error, para que la vista que lo muestra revierta su copia.
   */
  markRead(notification: Notification): Observable<Notification> {
    if (notification.is_read) return of(notification);
    this.replaceRecent({ ...notification, is_read: true, read_at: new Date().toISOString() });
    this.adjustCount(-1);
    const request$ = this.api.markOne(notification.id).pipe(
      tap((saved) => this.replaceRecent(saved)),
      catchError((err) => {
        this.replaceRecent(notification);
        this.adjustCount(+1);
        this.toast.error('No pudimos marcar el aviso como leído. Intenta de nuevo.');
        return throwError(() => err);
      }),
      shareReplay(1)
    );
    request$.subscribe({ error: () => undefined });
    return request$;
  }

  /** Marca todo como leído (optimista); revierte el panel y el contador si el servicio falla. */
  markAllRead(): Observable<number> {
    const previousRecent = this._recent();
    const previousCount = this._unreadCount();
    const readAt = new Date().toISOString();
    this._recent.set(previousRecent.map((n) => (n.is_read ? n : { ...n, is_read: true, read_at: readAt })));
    this._unreadCount.set(0);
    const request$ = this.api.markAll().pipe(
      map(({ updated }) => updated),
      catchError((err) => {
        this._recent.set(previousRecent);
        this._unreadCount.set(previousCount);
        this.toast.error('No pudimos marcar los avisos como leídos. Intenta de nuevo.');
        return throwError(() => err);
      }),
      shareReplay(1)
    );
    request$.subscribe({ error: () => undefined });
    return request$;
  }

  private applyCount(count: number, options: { reloadRecent?: boolean } = {}): void {
    const previous = this._unreadCount();
    this._unreadCount.set(count);
    if (previous !== null && count > previous) {
      this._arrivals.update((n) => n + 1);
      if ((options.reloadRecent ?? true) && this._recentState() !== 'idle') this.loadRecent();
    }
  }

  private adjustCount(delta: number): void {
    this._unreadCount.update((count) => (count === null ? count : Math.max(0, count + delta)));
  }

  private replaceRecent(updated: Notification): void {
    this._recent.update((items) => items.map((n) => (n.id === updated.id ? updated : n)));
  }
}
