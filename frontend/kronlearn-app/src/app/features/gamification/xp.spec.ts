import { formatSignedXp, formatXp, newTransactionsSince, sourceLabel, transactionLabel } from './xp';
import { PointsTransaction } from './gamification.api';

function tx(id: string, delta: number, balance_after: number, reason = ''): PointsTransaction {
  return { id, delta, balance_after, source: 'level_passed', source_ref: null, reason, created_at: '2026-12-04T13:00:00Z' };
}

describe('xp', () => {
  it('usa una sola unidad visible, con separador de miles chileno', () => {
    expect(formatXp(1250)).toBe('1.250 XP');
    expect(formatXp(null)).toBe('0 XP');
    expect(formatSignedXp(50)).toBe('+50 XP');
    expect(formatSignedXp(-20)).toBe('−20 XP');
  });

  it('describe el movimiento por su motivo o, si no hay, por su origen', () => {
    expect(transactionLabel({ source: 'level_passed', reason: 'Nivel completado: Variables' })).toBe(
      'Nivel completado: Variables'
    );
    expect(transactionLabel({ source: 'duel_result', reason: '' })).toBe('Duelo');
    expect(sourceLabel('desconocido')).toBe('Otro');
  });

  it('encuentra los movimientos nuevos siguiendo la cadena de saldos del ledger', () => {
    const history = [tx('c', 200, 450, 'Curso completado'), tx('b', 50, 250, 'Nivel 2'), tx('a', 50, 200, 'Nivel 1')];
    expect(newTransactionsSince(200, history)?.map((t) => t.id)).toEqual(['c', 'b']);
    expect(newTransactionsSince(250, history)?.map((t) => t.id)).toEqual(['c']);
  });

  it('devuelve null si la cadena no cierra dentro de la página', () => {
    expect(newTransactionsSince(0, [tx('c', 200, 450), tx('b', 50, 250)])).toBeNull();
  });
});
