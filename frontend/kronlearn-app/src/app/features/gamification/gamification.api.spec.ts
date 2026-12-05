import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { NotificationsApi } from '../notifications/notifications.api';
import { GamificationApi, RankingEntry, browserTimeZone } from './gamification.api';

describe('GamificationApi', () => {
  beforeEach(() => {
    // Sin providers locales: el topbar las inyecta desde el injector raíz (regresión NG0201).
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
  });

  afterEach(() => TestBed.inject(HttpTestingController).verify());

  it('GamificationApi y NotificationsApi se resuelven desde el injector raíz', () => {
    expect(TestBed.inject(GamificationApi)).toBeTruthy();
    expect(TestBed.inject(NotificationsApi)).toBeTruthy();
  });

  it('consulta el ranking público paginado (no el administrativo) y mapea el contrato del backend', () => {
    const api = TestBed.inject(GamificationApi);
    const http = TestBed.inject(HttpTestingController);
    let result: RankingEntry[] = [];

    api.getRanking(10, 20).subscribe((rows) => (result = rows));

    const req = http.expectOne(
      (r) =>
        r.url.endsWith('/api/v1/gamification/ranking') && r.params.get('limit') === '10' && r.params.get('offset') === '20'
    );
    expect(req.request.method).toBe('GET');
    req.flush([
      { rank: 21, handle: 'anon:abc', total_points: 300, is_me: false },
      { rank: 21, handle: 'anon:def', total_points: 300, is_me: true },
    ]);

    expect(result).toEqual([
      { position: 21, handle: 'anon:abc', points: 300, isMe: false, hidden: false },
      { position: 21, handle: 'anon:def', points: 300, isMe: true, hidden: false },
    ]);
  });

  it('pide la posición propia en /ranking/me', () => {
    const api = TestBed.inject(GamificationApi);
    const http = TestBed.inject(HttpTestingController);
    let me: RankingEntry | undefined;

    api.myRanking().subscribe((row) => (me = row));
    http.expectOne((r) => r.url.endsWith('/api/v1/gamification/ranking/me')).flush({
      rank: 57,
      handle: 'anon:me',
      total_points: 40,
      is_me: true,
    });

    expect(me).toEqual({ position: 57, handle: 'anon:me', points: 40, isMe: true, hidden: false });
  });

  it('envía la zona horaria del navegador al consultar la racha', () => {
    const api = TestBed.inject(GamificationApi);
    const http = TestBed.inject(HttpTestingController);

    api.streak().subscribe();

    const req = http.expectOne((r) => r.url.endsWith('/api/v1/gamification/streak/me'));
    expect(req.request.headers.get('X-Timezone')).toBe(browserTimeZone());
    req.flush({});
  });

  it('pagina el historial con limit y offset', () => {
    const api = TestBed.inject(GamificationApi);
    const http = TestBed.inject(HttpTestingController);

    api.history(10, 30).subscribe();

    const req = http.expectOne(
      (r) =>
        r.url.endsWith('/api/v1/gamification/points/me/history') &&
        r.params.get('limit') === '10' &&
        r.params.get('offset') === '30'
    );
    req.flush({ items: [], next_offset: null });
  });

  it('lee y guarda la preferencia de visibilidad en el leaderboard', () => {
    const api = TestBed.inject(GamificationApi);
    const http = TestBed.inject(HttpTestingController);

    api.updatePreferences({ show_in_leaderboard: false }).subscribe();
    const req = http.expectOne((r) => r.url.endsWith('/api/v1/gamification/preferences/me'));
    expect(req.request.method).toBe('PUT');
    expect(req.request.body).toEqual({ show_in_leaderboard: false });
    req.flush({ show_in_leaderboard: false });
  });

  it('envía el ajuste administrativo con el contrato del backend', () => {
    const api = TestBed.inject(GamificationApi);
    const http = TestBed.inject(HttpTestingController);

    api.adjustPoints({ target_user_ref: 'alumno', points: 30, reason: 'Corrección' }).subscribe();

    const req = http.expectOne((r) => r.url.endsWith('/api/v1/gamification/points/add'));
    expect(req.request.body).toEqual({ target_user_ref: 'alumno', points: 30, reason: 'Corrección' });
    req.flush({ user_ref: 'alumno', delta_points: 30, total_points: 30 });
  });
});
