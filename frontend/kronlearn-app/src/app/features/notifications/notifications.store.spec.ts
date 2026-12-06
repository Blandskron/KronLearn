import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ToastService } from '../../shared/services/toast.service';
import { NotificationsStore, RECENT_LIMIT } from './notifications.store';
import { makeNotification, makePage } from './testing';

describe('NotificationsStore', () => {
  let http: HttpTestingController;
  let store: NotificationsStore;

  const countReq = () => http.expectOne((r) => r.url.endsWith('/api/v1/notifications/me/unread-count'));
  const recentReq = () =>
    http.expectOne((r) => r.url.endsWith('/api/v1/notifications/me') && r.params.get('limit') === String(RECENT_LIMIT));

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    store = TestBed.inject(NotificationsStore);
  });

  afterEach(() => http.verify());

  it('el contador es el total del servicio y un error conserva el último valor (nunca 0)', () => {
    expect(store.unreadCount()).toBeNull();
    store.start();
    store.start(); // idempotente: una sola consulta
    countReq().flush({ unread_count: 35 });
    expect(store.unreadCount()).toBe(35);

    store.refreshCount();
    countReq().flush(null, { status: 503, statusText: 'Service Unavailable' });
    expect(store.unreadCount()).toBe(35);
  });

  it('avisos nuevos aumentan arrivals y recargan el panel ya abierto', () => {
    store.start();
    countReq().flush({ unread_count: 1 });
    store.loadRecent();
    recentReq().flush(makePage([makeNotification({ id: 1 })]));
    expect(store.arrivals()).toBe(0);

    store.refreshCount();
    countReq().flush({ unread_count: 2 });
    expect(store.arrivals()).toBe(1);
    recentReq().flush(makePage([makeNotification({ id: 2 }), makeNotification({ id: 1 })]));
    expect(store.recent().map((n) => n.id)).toEqual([2, 1]);
  });

  it('marcar leído es optimista y se revierte con aviso si el servicio falla', () => {
    store.loadRecent();
    recentReq().flush(makePage([makeNotification({ id: 7 })]));
    expect(store.unreadCount()).toBe(1);

    const failing = store.recent()[0];
    let failed = false;
    store.markRead(failing).subscribe({ error: () => (failed = true) });
    expect(store.unreadCount()).toBe(0);
    expect(store.recent()[0].is_read).toBe(true);

    http.expectOne((r) => r.method === 'PATCH' && r.url.endsWith('/7/read')).flush(null, { status: 502, statusText: 'x' });
    expect(failed).toBe(true);
    expect(store.unreadCount()).toBe(1);
    expect(store.recent()[0].is_read).toBe(false);
    expect(TestBed.inject(ToastService).type()).toBe('error');
  });

  it('marcar leído confirma con el aviso del servicio y no repite la petición si ya estaba leído', () => {
    store.loadRecent();
    recentReq().flush(makePage([makeNotification({ id: 7 })]));
    store.markRead(store.recent()[0]);
    http
      .expectOne((r) => r.method === 'PATCH')
      .flush(makeNotification({ id: 7, is_read: true, read_at: '2026-12-06T12:05:00Z' }));
    expect(store.recent()[0].read_at).toBe('2026-12-06T12:05:00Z');

    store.markRead(store.recent()[0]);
    http.expectNone((r) => r.method === 'PATCH');
  });

  it('marcar todas deja el contador en 0 y lo restaura si falla', () => {
    store.loadRecent();
    recentReq().flush(makePage([makeNotification({ id: 1 }), makeNotification({ id: 2 })]));
    store.markAllRead();
    expect(store.unreadCount()).toBe(0);
    expect(store.recent().every((n) => n.is_read)).toBe(true);
    http.expectOne((r) => r.url.endsWith('/mark-all-read')).flush(null, { status: 500, statusText: 'x' });
    expect(store.unreadCount()).toBe(2);
    expect(store.recent().some((n) => n.is_read)).toBe(false);
  });

  it('un error en la primera carga del panel deja el estado en error', () => {
    store.loadRecent();
    expect(store.recentState()).toBe('loading');
    recentReq().flush(null, { status: 503, statusText: 'x' });
    expect(store.recentState()).toBe('error');
  });
});
