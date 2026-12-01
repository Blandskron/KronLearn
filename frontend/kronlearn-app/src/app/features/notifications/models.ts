// src/features/notifications/models.ts

/**
 * Tipos válidos de notificación (sin riesgo de 422).
 * Estos deben reflejar EXACTAMENTE lo definido en el backend:
 * NotificationType = Literal[
 *   "coaching_feedback",
 *   "challenge_received",
 *   "challenge_status",
 *   "level_approved",
 *   "points_awarded",
 *   "system",
 *   "module_completed"
 * ]
 */
export enum NotificationType {
  COACHING_FEEDBACK = 'coaching_feedback',
  CHALLENGE_RECEIVED = 'challenge_received',
  CHALLENGE_STATUS = 'challenge_status',
  LEVEL_APPROVED = 'level_approved',
  POINTS_AWARDED = 'points_awarded',
  SYSTEM = 'system',
  MODULE_COMPLETED = 'module_completed',
}

// Estructura base del payload de notificaciones
export interface NotificationPayload {
  message: string;
  module_id?: string;
  points_awarded?: number;
  [key: string]: any;
}

export interface Notification {
  id?: number;
  user_ref: string;
  type: NotificationType;
  payload: NotificationPayload;
  is_read?: boolean;
  created_at?: string;
}
