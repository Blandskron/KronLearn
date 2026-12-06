import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, TestRequest, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { InboxPage } from './inbox.page';
import { makeNotification, makePage } from '../testing';

describe('InboxPage (bandeja de notificaciones)', () => {
  let http: HttpTestingController;

  const today = new Date().toISOString();
  const lastWeek = new Date(Date.now() - 8 * 86_400_000).toISOString();

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [InboxPage],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  const pageReq = (): TestRequest => http.expectOne((r) => r.url.endsWith('/api/v1/notifications/me'));
  const countReq = (): TestRequest => http.expectOne((r) => r.url.endsWith('/me/unread-count'));

  async function render(items = [makeNotification()], unread = items.filter((n) => !n.is_read).length) {
    const fixture = TestBed.createComponent(InboxPage);
    fixture.detectChanges();
    countReq().flush({ unread_count: unread });
    pageReq().flush(makePage(items, { unread_count: unread }));
    await fixture.whenStable();
    fixture.detectChanges();
    return fixture;
  }

  it('agrupa por día, anuncia las no leídas y nunca deja un aviso sin texto', async () => {
    const fixture = await render([
      makeNotification({ id: 2, created_at: today }),
      makeNotification({ id: 1, type: 'challenge_received', payload: { message: '', topic: 'Redes' }, is_read: true, created_at: lastWeek }),
    ]);
    const el: HTMLElement = fixture.nativeElement;
    expect([...el.querySelectorAll('.group__title')].map((h) => h.textContent?.trim())).toEqual(['Hoy', 'Anteriores']);
    const items = el.querySelectorAll('.item');
    expect(items[0].textContent).toContain('Sin leer:');
    expect(items[1].textContent).toContain('Reto sobre «Redes»');
    expect(items[1].querySelector('a')?.getAttribute('href')).toBe('/challenges/me');
    expect(el.querySelector('[role="tab"][aria-selected="true"]')?.textContent).toContain('Todas');
  });

  it('la pestaña "No leídas" pide solo no leídas y muestra "Estás al día" si no hay', async () => {
    const fixture = await render([makeNotification({ is_read: true })], 0);
    const tabs = fixture.nativeElement.querySelectorAll('[role="tab"]') as NodeListOf<HTMLButtonElement>;
    tabs[0].dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' }));
    fixture.detectChanges();

    const req = pageReq();
    expect(req.request.params.get('only_unread')).toBe('true');
    req.flush(makePage([], { unread_count: 0 }));
    await fixture.whenStable();
    fixture.detectChanges();

    expect(tabs[1].getAttribute('aria-selected')).toBe('true');
    expect(document.activeElement).toBe(tabs[1]);
    expect(fixture.nativeElement.textContent).toContain('Estás al día');
  });

  it('"Cargar más" agrega la página siguiente sin duplicar avisos', async () => {
    const first = Array.from({ length: 20 }, (_, i) => makeNotification({ id: 40 - i, created_at: today }));
    const fixture = TestBed.createComponent(InboxPage);
    fixture.detectChanges();
    countReq().flush({ unread_count: 25 });
    pageReq().flush(makePage(first, { total: 25, unread_count: 25 }));
    await fixture.whenStable();
    fixture.detectChanges();

    const buttons = [...(fixture.nativeElement as HTMLElement).querySelectorAll('kl-button')];
    const more = buttons.find((b) => b.textContent?.includes('Cargar más')) as HTMLElement;
    more.click();
    const req = pageReq();
    expect(req.request.params.get('offset')).toBe('20');
    req.flush(makePage([makeNotification({ id: 21 }), ...Array.from({ length: 5 }, (_, i) => makeNotification({ id: 20 - i }))], { total: 25 }));
    await fixture.whenStable();
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelectorAll('.item').length).toBe(25);
    expect(fixture.nativeElement.textContent).not.toContain('Cargar más');
  });

  it('marcar como leída es inmediato y se revierte si el servicio falla', async () => {
    const fixture = await render([makeNotification({ id: 9, created_at: today })]);
    const el: HTMLElement = fixture.nativeElement;
    const markButton = [...el.querySelectorAll('kl-button')].find((b) => b.textContent?.includes('Marcar como leída')) as HTMLElement;
    markButton.click();
    fixture.detectChanges();
    expect(el.querySelector('.item')?.classList).toContain('item--read');

    http.expectOne((r) => r.method === 'PATCH' && r.url.endsWith('/9/read')).flush(null, { status: 502, statusText: 'x' });
    await fixture.whenStable();
    fixture.detectChanges();
    expect(el.querySelector('.item')?.classList).not.toContain('item--read');
  });

  it('un error muestra estado de error con "Reintentar"', async () => {
    const fixture = TestBed.createComponent(InboxPage);
    fixture.detectChanges();
    countReq().flush({ unread_count: 0 });
    pageReq().flush(null, { status: 503, statusText: 'x' });
    await fixture.whenStable();
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('No pudimos cargar tus notificaciones');
    expect(fixture.nativeElement.textContent).toContain('Reintentar');
  });
});
