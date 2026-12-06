import { Award, Bell, Swords } from 'lucide-angular';
import {
  formatUnreadBadge,
  groupByDay,
  notificationAction,
  notificationIcon,
  notificationText,
  relativeTime,
} from './presentation';
import { makeNotification } from './testing';

describe('presentación de notificaciones', () => {
  const now = new Date(2026, 11, 6, 15, 0); // 6 dic 2026, 15:00 hora local

  it('el contador muestra "99+" sobre 99 y nada si no hay no leídas o no se conoce', () => {
    expect(formatUnreadBadge(null)).toBe('');
    expect(formatUnreadBadge(0)).toBe('');
    expect(formatUnreadBadge(35)).toBe('35');
    expect(formatUnreadBadge(99)).toBe('99');
    expect(formatUnreadBadge(100)).toBe('99+');
  });

  it('el texto nunca queda vacío, aunque el aviso sea anterior al contrato', () => {
    expect(notificationText(makeNotification())).toBe('¡Alcanzaste el rango Practicante!');
    expect(notificationText(makeNotification({ type: 'challenge_received', payload: { message: '', topic: 'Redes' } }))).toBe(
      'Reto sobre «Redes»'
    );
    expect(notificationText(makeNotification({ type: 'streak_lost', payload: {} }))).toBe('Racha');
    expect(notificationText(makeNotification({ type: 'tipo_antiguo', payload: {} }))).toBe('Aviso');
  });

  it('cada tipo con destino lleva a una ruta interna fija; el resto no tiene acción', () => {
    expect(notificationAction({ type: 'challenge_status' })).toEqual({ route: '/challenges/me', label: 'Ver reto' });
    expect(notificationAction({ type: 'badge_awarded' })?.route).toBe('/gamification/points');
    expect(notificationAction({ type: 'certificate_review_requested' })?.route).toBe('/autoria/revisiones');
    expect(notificationAction({ type: 'certificate_review_decided' })?.route).toBe('/mis-certificaciones');
    expect(notificationAction({ type: 'system' })).toBeNull(); // tipo retirado: sin acción
    expect(notificationIcon({ type: 'challenge_received' })).toBe(Swords);
    expect(notificationIcon({ type: 'badge_awarded' })).toBe(Award);
    expect(notificationIcon({ type: 'system' })).toBe(Bell);
  });

  it('fechas relativas en español', () => {
    const minutesAgo = (m: number) => new Date(now.getTime() - m * 60_000).toISOString();
    expect(relativeTime(minutesAgo(0.5), now)).toBe('hace un momento');
    expect(relativeTime(minutesAgo(5), now)).toBe('hace 5 minutos');
    expect(relativeTime(minutesAgo(180), now)).toBe('hace 3 horas');
    expect(relativeTime(new Date(2026, 11, 5, 20, 0).toISOString(), now)).toBe('hace 19 horas'); // menos de 24 h
    expect(relativeTime(new Date(2026, 11, 5, 8, 0).toISOString(), now)).toBe('ayer');
    expect(relativeTime(new Date(2026, 11, 2, 8, 0).toISOString(), now)).toBe('hace 4 días');
    expect(relativeTime(new Date(2026, 10, 20, 9, 0).toISOString(), now)).toMatch(/^20 nov/);
  });

  it('agrupa por día local y omite grupos vacíos', () => {
    const items = [
      makeNotification({ id: 3, created_at: new Date(2026, 11, 6, 9, 0).toISOString() }),
      makeNotification({ id: 2, created_at: new Date(2026, 11, 5, 23, 30).toISOString() }),
      makeNotification({ id: 1, created_at: new Date(2026, 10, 30, 8, 0).toISOString() }),
    ];
    const groups = groupByDay(items, now);
    expect(groups.map((g) => [g.label, g.items.map((n) => n.id)])).toEqual([
      ['Hoy', [3]],
      ['Ayer', [2]],
      ['Anteriores', [1]],
    ]);
    expect(groupByDay([items[2]], now).map((g) => g.key)).toEqual(['earlier']);
  });
});
