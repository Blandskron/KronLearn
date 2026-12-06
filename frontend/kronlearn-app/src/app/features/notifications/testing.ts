import { Notification, NotificationsPage } from './models';

/** Aviso de prueba con el formato de `NotificationOutContract`. */
export function makeNotification(overrides: Partial<Notification> = {}): Notification {
  return {
    id: 1,
    user_ref: 'u1',
    type: 'badge_awarded',
    payload: { message: '¡Alcanzaste el rango Practicante!' },
    is_read: false,
    created_at: '2026-12-06T12:00:00Z',
    read_at: null,
    ...overrides,
  };
}

export function makePage(items: Notification[], extra: Partial<NotificationsPage> = {}): NotificationsPage {
  return {
    items,
    total: items.length,
    limit: 20,
    offset: 0,
    unread_count: items.filter((n) => !n.is_read).length,
    ...extra,
  };
}
