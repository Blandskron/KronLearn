import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Router, provideRouter } from '@angular/router';
import { NotificationsPanelComponent } from './notifications-panel.component';
import { makeNotification, makePage } from '../testing';

describe('NotificationsPanelComponent (campana)', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [NotificationsPanelComponent],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  async function render(page = makePage([makeNotification({ id: 1, type: 'challenge_received', payload: { message: 'Te retaron' } })])) {
    const fixture = TestBed.createComponent(NotificationsPanelComponent);
    fixture.detectChanges();
    http.expectOne((r) => r.url.endsWith('/api/v1/notifications/me')).flush(page);
    await fixture.whenStable();
    fixture.detectChanges();
    return fixture;
  }

  it('es un diálogo con nombre, acciones con contexto para lectores de pantalla y enlace a la bandeja', async () => {
    const fixture = await render();
    const el: HTMLElement = fixture.nativeElement;
    const dialog = el.querySelector('[role="dialog"]') as HTMLElement;
    expect(dialog.getAttribute('aria-labelledby')).toBe('notif-panel-title');
    expect(el.querySelector('#notif-panel-title')?.textContent).toBe('Notificaciones');
    const buttons = [...el.querySelectorAll('.item button')].map((b) =>
      (b.getAttribute('aria-label') ?? b.textContent)?.replace(/\s+/g, ' ').trim()
    );
    expect(buttons).toEqual(['Ver reto: Te retaron', 'Marcar como leída: Te retaron']);
    expect(el.querySelector('a.panel__all')?.getAttribute('href')).toBe('/notifications/inbox');
  });

  it('abrir un aviso lo marca como leído, navega a su destino y pide cerrar el panel', async () => {
    const fixture = await render();
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
    let closed = false;
    fixture.componentInstance.closed.subscribe(() => (closed = true));

    (fixture.nativeElement.querySelector('.item__btn--primary') as HTMLButtonElement).click();
    http.expectOne((r) => r.method === 'PATCH' && r.url.endsWith('/1/read')).flush(makeNotification({ id: 1, is_read: true }));
    expect(navigate).toHaveBeenCalledWith('/challenges/me');
    expect(closed).toBe(true);
  });

  it('sin no leídas no ofrece "Marcar todas"; sin avisos muestra el estado vacío', async () => {
    const fixture = await render(makePage([]));
    expect(fixture.nativeElement.textContent).not.toContain('Marcar todas');
    expect(fixture.nativeElement.textContent).toContain('No tienes notificaciones');
  });
});
