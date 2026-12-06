import { Award, Bell, ClipboardCheck, Flame, Swords } from 'lucide-angular';
import { Notification, notificationTypeLabel } from './models';

/** Destino interno de un aviso. Las rutas salen de este mapa, nunca del payload (evita redirecciones abiertas). */
export interface NotificationAction {
  route: string;
  label: string;
}

const ACTIONS: Readonly<Record<string, NotificationAction>> = {
  challenge_received: { route: '/challenges/me', label: 'Ver reto' },
  challenge_status: { route: '/challenges/me', label: 'Ver reto' },
  badge_awarded: { route: '/gamification/points', label: 'Ver mi progreso' },
  streak_lost: { route: '/gamification/points', label: 'Ver mi racha' },
  certificate_review_requested: { route: '/autoria/revisiones', label: 'Revisar' },
  certificate_review_decided: { route: '/mis-certificaciones', label: 'Ver mis certificados' },
};

const ICONS: Readonly<Record<string, typeof Bell>> = {
  challenge_received: Swords,
  challenge_status: Swords,
  badge_awarded: Award,
  streak_lost: Flame,
  certificate_review_requested: ClipboardCheck,
  certificate_review_decided: Award,
};

export function notificationAction(n: Pick<Notification, 'type'>): NotificationAction | null {
  return ACTIONS[n.type] ?? null;
}

export function notificationIcon(n: Pick<Notification, 'type'>): typeof Bell {
  return ICONS[n.type] ?? Bell;
}

/** Texto visible: nunca vacío, aunque el aviso sea anterior al contrato que exige `message`. */
export function notificationText(n: Pick<Notification, 'type' | 'payload'>): string {
  const message = n.payload.message?.trim();
  if (message) return message;
  const topic = n.payload.topic?.trim();
  if (topic) return `Reto sobre «${topic}»`;
  return notificationTypeLabel(n.type);
}

/** "99+" sobre 99; vacío si aún no se conoce o no hay no leídas. */
export function formatUnreadBadge(count: number | null): string {
  if (!count || count < 0) return '';
  return count > 99 ? '99+' : String(count);
}

const RELATIVE = new Intl.RelativeTimeFormat('es-CL', { numeric: 'auto' });
const SHORT_DATE = new Intl.DateTimeFormat('es-CL', { day: 'numeric', month: 'short' });
const SHORT_DATE_YEAR = new Intl.DateTimeFormat('es-CL', { day: 'numeric', month: 'short', year: 'numeric' });
const FULL_DATE = new Intl.DateTimeFormat('es-CL', { dateStyle: 'long', timeStyle: 'short' });

/** "hace 5 minutos", "ayer", "3 dic." en español de Chile y en la zona horaria del navegador. */
export function relativeTime(iso: string, now: Date = new Date()): string {
  const date = new Date(iso);
  const seconds = Math.round((date.getTime() - now.getTime()) / 1000);
  const abs = Math.abs(seconds);
  if (abs < 60) return 'hace un momento';
  if (abs < 3600) return RELATIVE.format(Math.round(seconds / 60), 'minute');
  if (abs < 86400) return RELATIVE.format(Math.round(seconds / 3600), 'hour');
  const days = dayDiff(date, now);
  if (days < 7) return RELATIVE.format(-days, 'day');
  return (date.getFullYear() === now.getFullYear() ? SHORT_DATE : SHORT_DATE_YEAR).format(date);
}

/** Fecha completa para `title` y lectores de pantalla. */
export function absoluteTime(iso: string): string {
  return FULL_DATE.format(new Date(iso));
}

export type DayGroupKey = 'today' | 'yesterday' | 'earlier';

export interface DayGroup<T> {
  key: DayGroupKey;
  label: string;
  items: T[];
}

const GROUP_LABELS: Record<DayGroupKey, string> = { today: 'Hoy', yesterday: 'Ayer', earlier: 'Anteriores' };

/** Agrupa avisos (ya ordenados del más reciente al más antiguo) por día local; omite grupos vacíos. */
export function groupByDay<T extends Pick<Notification, 'created_at'>>(items: T[], now: Date = new Date()): DayGroup<T>[] {
  const groups: Record<DayGroupKey, T[]> = { today: [], yesterday: [], earlier: [] };
  for (const item of items) {
    const days = dayDiff(new Date(item.created_at), now);
    groups[days <= 0 ? 'today' : days === 1 ? 'yesterday' : 'earlier'].push(item);
  }
  return (Object.keys(groups) as DayGroupKey[])
    .filter((key) => groups[key].length > 0)
    .map((key) => ({ key, label: GROUP_LABELS[key], items: groups[key] }));
}

/** Días calendario locales entre `date` y `now` (0 = mismo día). */
function dayDiff(date: Date, now: Date): number {
  const startOf = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  return Math.round((startOf(now) - startOf(date)) / 86400000);
}
