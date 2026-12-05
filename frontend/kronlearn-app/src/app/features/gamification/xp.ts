// src/app/features/gamification/xp.ts
// Fuente única de la unidad visible ("XP") y de los textos derivados, para que todas las vistas digan lo mismo.

import { PointsSource, PointsTransaction } from './gamification.api';

export const XP_UNIT = 'XP';

const numberFormat = new Intl.NumberFormat('es-CL');

/** "1.250 XP" */
export function formatXp(value: number | null | undefined): string {
  return `${numberFormat.format(value ?? 0)} ${XP_UNIT}`;
}

/** "+50 XP" / "−20 XP" (signo menos tipográfico para lectores de pantalla y legibilidad). */
export function formatSignedXp(delta: number): string {
  const sign = delta > 0 ? '+' : delta < 0 ? '−' : '';
  return `${sign}${numberFormat.format(Math.abs(delta))} ${XP_UNIT}`;
}

const SOURCE_LABELS: Record<PointsSource, string> = {
  level_passed: 'Nivel aprobado',
  course_completed: 'Curso completado',
  duel_result: 'Duelo',
  activity_completed: 'Actividad completada',
  admin_adjustment: 'Ajuste de un administrador',
  migration: 'Saldo inicial',
  consolidated: 'Saldo consolidado',
  other: 'Otro',
};

export function sourceLabel(source: string): string {
  return SOURCE_LABELS[source as PointsSource] ?? SOURCE_LABELS.other;
}

/** Texto del movimiento: el motivo si existe, si no el origen. */
export function transactionLabel(tx: Pick<PointsTransaction, 'source' | 'reason'>): string {
  return tx.reason?.trim() || sourceLabel(tx.source);
}

/**
 * Movimientos nuevos entre dos saldos conocidos, siguiendo la cadena `balance_after` del historial
 * (más reciente primero) hasta encontrar el saldo anterior. No depende del reloj del cliente.
 * Devuelve `null` si la cadena no cierra dentro de la página recibida.
 */
export function newTransactionsSince(previousTotal: number, history: PointsTransaction[]): PointsTransaction[] | null {
  const fresh: PointsTransaction[] = [];
  for (const tx of history) {
    fresh.push(tx);
    // Saldo antes de este movimiento = saldo anterior conocido → la cadena de nuevos cierra aquí.
    if (tx.balance_after - tx.delta === previousTotal) {
      return fresh;
    }
  }
  return null;
}

const dayFormat = new Intl.DateTimeFormat('es-CL', { day: 'numeric', month: 'short', year: 'numeric' });
const dateTimeFormat = new Intl.DateTimeFormat('es-CL', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
});

/** "4 dic 2026" (la app no registra un locale de Angular; Intl formatea en español sin depender de él). */
export function formatDay(iso: string | null): string {
  return iso ? dayFormat.format(new Date(iso)) : '';
}

/** "4 dic 2026, 10:38" en la zona horaria del navegador. */
export function formatDateTime(iso: string): string {
  return dateTimeFormat.format(new Date(iso));
}
