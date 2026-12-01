import { Injectable } from '@angular/core';
import { Subject } from 'rxjs';

/**
 * Servicio global de eventos de la app.
 * Permite comunicar acciones entre componentes sin relación directa.
 */
@Injectable({ providedIn: 'root' })
export class AppEventsService {
  /** Se emite cuando cambian los puntos del usuario */
  pointsUpdated$ = new Subject<void>();

  /** Se emite cuando se crean nuevas notificaciones */
  notificationsUpdated$ = new Subject<void>();

  emitPointsRefresh() {
    this.pointsUpdated$.next();
  }

  emitNotifsRefresh() {
    this.notificationsUpdated$.next();
  }
}
