import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AppEventsService } from '../../core/state/app-events.service';
import { ToastService } from '../../shared/services/toast.service';
import { PointsBalance } from './gamification.api';
import { ProgressStore } from './progress.store';

function balance(total: number, level = 1, name = 'Explorador'): PointsBalance {
  return {
    user_ref: 'u1',
    total_points: total,
    tier: { level, code: name.toLowerCase(), name, min_points: (level - 1) * 5000 },
    next_tier: null,
    points_to_next_tier: null,
    tier_progress: 0,
  };
}

describe('ProgressStore', () => {
  let http: HttpTestingController;
  let store: ProgressStore;
  let toast: ToastService;

  const balanceReq = () => http.expectOne((r) => r.url.endsWith('/api/v1/gamification/points/me'));

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    store = TestBed.inject(ProgressStore);
    toast = TestBed.inject(ToastService);
  });

  afterEach(() => http.verify());

  it('un error deja el estado en error, nunca un saldo de 0', () => {
    store.ensureLoaded();
    balanceReq().flush({ detail: 'caído' }, { status: 503, statusText: 'Service Unavailable' });
    expect(store.state()).toBe('error');
    expect(store.totalXp()).toBeNull();
  });

  it('anuncia "+N XP" con el motivo real del ledger tras un evento de puntos', () => {
    store.ensureLoaded();
    balanceReq().flush(balance(4980));

    TestBed.inject(AppEventsService).emitPointsRefresh();
    balanceReq().flush(balance(5030, 2, 'Practicante'));
    http.expectOne((r) => r.url.endsWith('/points/me/history')).flush({
      items: [
        {
          id: 't2',
          delta: 50,
          balance_after: 5030,
          source: 'level_passed',
          source_ref: 'lvl-2',
          reason: 'Nivel completado: Bucles',
          created_at: '2026-12-04T13:00:00Z',
        },
        {
          id: 't1',
          delta: 50,
          balance_after: 4980,
          source: 'level_passed',
          source_ref: 'lvl-1',
          reason: 'Nivel completado: Variables',
          created_at: '2026-12-03T13:00:00Z',
        },
      ],
      next_offset: 2,
    });

    expect(toast.message()).toBe('+50 XP · Nivel completado: Bucles · ¡Nuevo rango: Practicante!');
    expect(toast.type()).toBe('success');
    expect(store.revision()).toBe(1);
  });

  it('no anuncia nada si el saldo no cambió', () => {
    store.ensureLoaded();
    balanceReq().flush(balance(100));
    TestBed.inject(AppEventsService).emitPointsRefresh();
    balanceReq().flush(balance(100));
    expect(toast.message()).toBeNull();
    expect(store.revision()).toBe(0);
  });

  it('conserva el último saldo conocido si un refresco posterior falla', () => {
    store.ensureLoaded();
    balanceReq().flush(balance(300));
    store.refresh();
    balanceReq().flush(null, { status: 502, statusText: 'Bad Gateway' });
    expect(store.totalXp()).toBe(300);
    expect(store.state()).toBe('ready');
  });
});
