import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { RankingPage, buildGlobalBoard } from './ranking.page';

const top = Array.from({ length: 10 }, (_, i) => ({
  rank: i + 1,
  handle: `anon:${i}`,
  total_points: 1000 - i * 10,
  is_me: false,
}));

describe('RankingPage', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [RankingPage],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  async function render() {
    const fixture = TestBed.createComponent(RankingPage);
    fixture.detectChanges();
    TestBed.tick(); // ejecuta los efectos que disparan las peticiones de rxResource
    return fixture;
  }

  it('no duplica tu fila si ya estás en el top visible', () => {
    const me = { position: 3, handle: 'anon:2', points: 980, isMe: true, hidden: false };
    const rows = top.map((r) => ({
      position: r.rank,
      handle: r.handle,
      points: r.total_points,
      isMe: r.rank === 3,
      hidden: false,
    }));
    expect(buildGlobalBoard(rows, me).meOutside).toBeNull();
  });

  it('muestra "Tu posición" debajo del top 10 cuando estás fuera de él', async () => {
    const fixture = await render();
    http.expectOne((r) => r.url.endsWith('/gamification/ranking') && r.params.get('limit') === '10').flush(top);
    http.expectOne((r) => r.url.endsWith('/gamification/ranking/me')).flush({
      rank: 57,
      handle: 'anon:yo',
      total_points: 40,
      is_me: true,
    });
    await fixture.whenStable();
    fixture.detectChanges();

    const el: HTMLElement = fixture.nativeElement;
    const rows = el.querySelectorAll('tbody tr:not(.board__gap)');
    expect(rows.length).toBe(11);
    const mine = el.querySelector('tr[aria-current="true"]') as HTMLElement;
    expect(mine.textContent).toContain('57');
    expect(mine.textContent).toContain('Tú');
    expect(mine.textContent).toContain('40 XP');
    // Medallas con texto accesible, no solo emoji o color.
    expect(el.querySelector('.podium .sr-only')?.textContent).toBe('Primer lugar');
    expect(el.querySelector('table caption')).toBeTruthy();
  });

  it('las flechas del teclado cambian de pestaña y cargan la liga solo al abrirla', async () => {
    const fixture = await render();
    http.expectOne((r) => r.url.endsWith('/gamification/ranking')).flush(top);
    http.expectOne((r) => r.url.endsWith('/gamification/ranking/me')).flush({ ...top[0], is_me: true });
    http.expectNone((r) => r.url.includes('/leagues/weekly'));

    const tabs = fixture.nativeElement.querySelectorAll('[role="tab"]') as NodeListOf<HTMLButtonElement>;
    expect(tabs[0].getAttribute('aria-selected')).toBe('true');
    tabs[0].dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' }));
    fixture.detectChanges();
    TestBed.tick();

    expect(tabs[1].getAttribute('aria-selected')).toBe('true');
    expect(document.activeElement).toBe(tabs[1]);
    http.expectOne((r) => r.url.includes('/leagues/weekly')).flush([
      { rank: 1, handle: 'anon:x', wins: 2, points: 180, is_me: false },
      { rank: 2, handle: 'anon:yo', wins: 1, points: 90, is_me: true },
    ]);
    await fixture.whenStable();
    fixture.detectChanges();

    const panel: HTMLElement = fixture.nativeElement.querySelector('#panel-league');
    expect(panel.textContent).toContain('Puntaje de liga');
    expect(panel.querySelector('tr[aria-current="true"]')?.textContent).toContain('Tú');
  });

  it('si te ocultaste, avisa y no agrega una fila tuya que los demás no ven', async () => {
    const fixture = await render();
    http.expectOne((r) => r.url.endsWith('/gamification/ranking')).flush(top);
    http.expectOne((r) => r.url.endsWith('/gamification/ranking/me')).flush({
      rank: 57,
      handle: 'anon:yo',
      total_points: 40,
      is_me: true,
      hidden: true,
    });
    await fixture.whenStable();
    fixture.detectChanges();

    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('[role="note"]')?.textContent).toContain('Elegiste no aparecer');
    expect(el.querySelector('tr[aria-current="true"]')).toBeNull();
    expect(el.querySelectorAll('tbody tr').length).toBe(10);
  });

  it('un error muestra estado de error con reintento', async () => {
    const fixture = await render();
    const me = http.expectOne((r) => r.url.endsWith('/gamification/ranking/me'));
    http.expectOne((r) => r.url.endsWith('/gamification/ranking')).flush(null, { status: 503, statusText: 'x' });
    expect(me.cancelled).toBe(true); // forkJoin cancela la otra petición: sin trabajo de red inútil
    await fixture.whenStable();
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('No pudimos cargar el leaderboard');
    expect(fixture.nativeElement.textContent).toContain('Reintentar');
  });
});
