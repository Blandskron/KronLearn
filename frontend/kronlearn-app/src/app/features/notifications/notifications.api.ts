import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { Notification, NotificationsPage } from './models';

export interface NotificationsQuery {
  limit?: number;
  offset?: number;
  onlyUnread?: boolean;
}

/**
 * Lectura y marcado de los avisos del usuario (contrato `kronlearn_shared.contracts.notifications`).
 * El envío es solo entre servicios (X-API-KEY): el navegador nunca llama a `/send`.
 */
@Injectable({ providedIn: 'root' })
export class NotificationsApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);

  private get base(): string {
    return `${this.endpoints.notifications}/api/v1/notifications`;
  }

  /** Avisos más recientes primero (leídos y no leídos) con el total de no leídos en `unread_count`. */
  mine(query: NotificationsQuery = {}) {
    let params = new HttpParams();
    if (query.limit !== undefined) params = params.set('limit', query.limit);
    if (query.offset !== undefined) params = params.set('offset', query.offset);
    if (query.onlyUnread) params = params.set('only_unread', true);
    return this.http.get<NotificationsPage>(`${this.base}/me`, { params });
  }

  /** Consulta liviana para la campana. */
  unreadCount() {
    return this.http.get<{ unread_count: number }>(`${this.base}/me/unread-count`);
  }

  /** Idempotente; responde el aviso actualizado o 404 si no existe o es de otra persona. */
  markOne(id: number) {
    return this.http.patch<Notification>(`${this.base}/${id}/read`, {});
  }

  markAll() {
    return this.http.post<{ updated: number }>(`${this.base}/mark-all-read`, {});
  }
}
