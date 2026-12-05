import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { PointsPage, lastSevenDays } from './points.page';

const STREAK = {
  user_ref: 'u1',
  current_streak: 2,
  longest_streak: 5,
  freeze_available: 1,
  timezone: 'America/Santiago',
  last_study_date: '2026-12-04',
  studied_today: true,
  at_risk: false,
  active_dates: ['2026-12-03', '2026-12-04'],
};

describe('PointsPage (Mi progreso)', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [PointsPage],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    http = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(PointsPage);
    fixture.detectChanges();
    TestBed.tick(); // ejecuta los efectos que disparan las peticiones de rxResource
    return fixture;
  }

  function flushSecondary() {
    http.expectOne((r) => r.url.endsWith('/streak/me')).flush(STREAK);
    http.expectOne((r) => r.url.endsWith('/badges/me')).flush({ user_ref: 'u1', total_points: 0, items: [] });
  }

  it('si gamificación falla, muestra error con reintento y nunca "0 XP"', async () => {
    const fixture = await render();
    http.expectOne((r) => r.url.endsWith('/points/me')).flush(null, { status: 503, statusText: 'x' });
    http.expectOne((r) => r.url.endsWith('/points/me/history')).flush({ items: [], next_offset: null });
    flushSecondary();
    await fixture.whenStable();
    fixture.detectChanges();

    const text: string = fixture.nativeElement.textContent;
    expect(text).toContain('No pudimos cargar tu XP');
    expect(text).toContain('Reintentar');
    expect(text).not.toContain('0 XP');
    expect(fixture.nativeElement.querySelector('h1')?.textContent).toContain('Mi progreso');
  });

  it('muestra saldo, rango, avance, racha e historial vacío con su estado', async () => {
    const fixture = await render();
    http.expectOne((r) => r.url.endsWith('/points/me')).flush({
      user_ref: 'u1',
      total_points: 7500,
      tier: { level: 2, code: 'practicante', name: 'Practicante', min_points: 5000 },
      next_tier: { level: 3, code: 'especialista', name: 'Especialista', min_points: 10000 },
      points_to_next_tier: 2500,
      tier_progress: 0.5,
    });
    http.expectOne((r) => r.url.endsWith('/points/me/history')).flush({ items: [], next_offset: null });
    flushSecondary();
    await fixture.whenStable();
    fixture.detectChanges();

    const el: HTMLElement = fixture.nativeElement;
    expect(el.textContent).toContain('7.500 XP');
    expect(el.textContent).toContain('Practicante');
    expect(el.textContent).toContain('2.500 XP');
    expect(el.querySelector('[role="progressbar"]')?.getAttribute('aria-valuenow')).toBe('50');
    expect(el.textContent).toContain('Ya estudiaste hoy');
    expect(el.textContent).toContain('Aún no tienes movimientos');
  });

  it('pinta los últimos 7 días en la zona horaria del usuario', () => {
    const days = lastSevenDays(STREAK, new Date('2026-12-05T02:00:00Z')); // 23:00 del 4 en Santiago
    expect(days.at(-1)?.iso).toBe('2026-12-04');
    expect(days.at(-1)?.today).toBe(true);
    expect(days.filter((d) => d.studied).map((d) => d.iso)).toEqual(['2026-12-03', '2026-12-04']);
    expect(days.at(-1)?.label).toContain('con estudio');
  });
});
