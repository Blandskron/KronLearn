import { formatDate } from '@angular/common';
import './app.config';

describe('appConfig', () => {
  it('registra el locale es para los pipes de fecha en español (foro, evaluaciones)', () => {
    expect(formatDate('2026-01-15T12:00:00Z', 'mediumDate', 'es', 'UTC')).toBe('15 ene 2026');
  });
});
