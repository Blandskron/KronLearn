// src/features/notifications/models.ts

/**
 * Tipos de aviso vigentes. Espejo de `NotificationTypeLiteral` en kronlearn_shared.contracts.notifications
 * (contrato 2.0.0). El frontend solo los lee: los avisos los envían los servicios.
 */
export enum NotificationType {
  CHALLENGE_RECEIVED = 'challenge_received',
  CHALLENGE_STATUS = 'challenge_status',
  BADGE_AWARDED = 'badge_awarded',
  STREAK_LOST = 'streak_lost',
  CERTIFICATE_REVIEW_REQUESTED = 'certificate_review_requested',
  CERTIFICATE_REVIEW_DECIDED = 'certificate_review_decided',
}

/**
 * Etiqueta visible de cada tipo (la bandeja nunca muestra el identificador técnico). Los avisos guardados con
 * tipos retirados del contrato se muestran como "Aviso".
 */
export const NOTIFICATION_TYPE_LABELS: Record<NotificationType, string> = {
  [NotificationType.CHALLENGE_RECEIVED]: 'Desafío recibido',
  [NotificationType.CHALLENGE_STATUS]: 'Estado del desafío',
  [NotificationType.BADGE_AWARDED]: 'Nuevo rango',
  [NotificationType.STREAK_LOST]: 'Racha',
  [NotificationType.CERTIFICATE_REVIEW_REQUESTED]: 'Revisión de certificado',
  [NotificationType.CERTIFICATE_REVIEW_DECIDED]: 'Tu certificado',
};

export function notificationTypeLabel(type: string): string {
  return NOTIFICATION_TYPE_LABELS[type as NotificationType] ?? 'Aviso';
}

/**
 * Payload de un aviso (espejo de `NotificationPayloadContract` en kronlearn_shared.contracts.notifications).
 * `message` es el texto visible. Los avisos guardados antes del contrato 1.0.0 pueden no traerlo.
 * Nunca trae el user_ref de otra persona: a terceros se los nombra por su handle seudonimizado.
 */
export interface NotificationPayload {
  message?: string;
  points_awarded?: number;
  /** badge_awarded */
  badge_code?: string;
  tier_level?: number;
  tier_name?: string;
  /** streak_lost */
  previous_streak?: number;
  /** challenge_received / challenge_status */
  challenge_id?: string;
  topic?: string;
  status?: string;
  challenger_handle?: string;
  actor_handle?: string;
  /** certificate_review_requested / certificate_review_decided */
  review_id?: string;
  course_id?: string;
  course_title?: string;
  certificate_code?: string;
  [key: string]: unknown;
}

/** Aviso tal como lo entrega `GET /me` (espejo de `NotificationOutContract`). */
export interface Notification {
  id: number;
  user_ref: string;
  /** Abierto: puede llegar un tipo antiguo que ya no está en `NotificationType`. */
  type: string;
  payload: NotificationPayload;
  is_read: boolean;
  created_at: string;
  /** Cuándo se marcó como leído (null si sigue sin leer o es anterior a 2026-12). */
  read_at: string | null;
}

/** Respuesta de `GET /me` (espejo de `NotificationsPageContract`). */
export interface NotificationsPage {
  items: Notification[];
  total: number;
  limit: number;
  offset: number;
  /** No leídos en total, no solo los de la página. */
  unread_count: number;
}
