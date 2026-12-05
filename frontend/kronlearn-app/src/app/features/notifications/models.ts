// src/features/notifications/models.ts

/**
 * Tipos válidos de notificación. Deben coincidir con `NotificationType` en
 * backend/kronlearn-notifications-service/app/schemas/notification.py (otro valor responde 422).
 */
export enum NotificationType {
  COACHING_FEEDBACK = 'coaching_feedback',
  CHALLENGE_RECEIVED = 'challenge_received',
  CHALLENGE_SENT = 'challenge_sent',
  CHALLENGE_STATUS = 'challenge_status',
  LEVEL_APPROVED = 'level_approved',
  POINTS_AWARDED = 'points_awarded',
  SYSTEM = 'system',
  MODULE_COMPLETED = 'module_completed',
  COURSE_DESIGNED = 'course_designed',
  EVALUATION_READY = 'evaluation_ready',
  ROUTE_ADAPTED = 'route_adapted',
  BADGE_AWARDED = 'badge_awarded',
  STREAK_LOST = 'streak_lost',
}

/** Etiqueta visible de cada tipo (la bandeja nunca muestra el identificador técnico). */
export const NOTIFICATION_TYPE_LABELS: Record<NotificationType, string> = {
  [NotificationType.COACHING_FEEDBACK]: 'Retroalimentación',
  [NotificationType.CHALLENGE_RECEIVED]: 'Desafío recibido',
  [NotificationType.CHALLENGE_SENT]: 'Desafío enviado',
  [NotificationType.CHALLENGE_STATUS]: 'Estado del desafío',
  [NotificationType.LEVEL_APPROVED]: 'Nivel aprobado',
  [NotificationType.POINTS_AWARDED]: 'XP ganados',
  [NotificationType.SYSTEM]: 'Aviso',
  [NotificationType.MODULE_COMPLETED]: 'Módulo completado',
  [NotificationType.COURSE_DESIGNED]: 'Curso listo',
  [NotificationType.EVALUATION_READY]: 'Evaluación lista',
  [NotificationType.ROUTE_ADAPTED]: 'Ruta adaptada',
  [NotificationType.BADGE_AWARDED]: 'Nuevo rango',
  [NotificationType.STREAK_LOST]: 'Racha',
};

export function notificationTypeLabel(type: string): string {
  return NOTIFICATION_TYPE_LABELS[type as NotificationType] ?? 'Aviso';
}

// Estructura base del payload de notificaciones
export interface NotificationPayload {
  message: string;
  module_id?: string;
  points_awarded?: number;
  /** badge_awarded */
  badge_code?: string;
  tier_level?: number;
  tier_name?: string;
  /** streak_lost */
  previous_streak?: number;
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
