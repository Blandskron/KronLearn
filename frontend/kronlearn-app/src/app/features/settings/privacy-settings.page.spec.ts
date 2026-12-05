import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { SettingsPrivacyPage } from './privacy-settings.page';

describe('SettingsPrivacyPage · visibilidad en el leaderboard', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [SettingsPrivacyPage],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    http = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(SettingsPrivacyPage);
    fixture.detectChanges();
    http.expectOne((r) => r.url.endsWith('/privacy/notice')).flush({
      policy_version: '2026.12.1',
      controller: 'KronLearn',
      purposes: [],
      rights: [],
    });
    http.expectOne((r) => r.url.endsWith('/gamification/preferences/me')).flush({ show_in_leaderboard: true });
    await fixture.whenStable();
    fixture.detectChanges();
    return fixture;
  }

  it('muestra un interruptor accesible con el estado guardado', async () => {
    const fixture = await render();
    const toggle = fixture.nativeElement.querySelector('input[role="switch"]') as HTMLInputElement;
    expect(toggle.checked).toBe(true);
    expect(toggle.getAttribute('aria-describedby')).toBe('leaderboard-help');
    expect(fixture.nativeElement.querySelector('#leaderboard-help')?.textContent).toContain('alias anónimo');
  });

  it('al desactivarlo guarda la preferencia y confirma', async () => {
    const fixture = await render();
    const toggle = fixture.nativeElement.querySelector('input[role="switch"]') as HTMLInputElement;
    toggle.checked = false;
    toggle.dispatchEvent(new Event('change'));

    const req = http.expectOne((r) => r.method === 'PUT' && r.url.endsWith('/gamification/preferences/me'));
    expect(req.request.body).toEqual({ show_in_leaderboard: false });
    req.flush({ show_in_leaderboard: false });
    await fixture.whenStable();
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Ya no apareces en el leaderboard.');
  });

  it('si falla el guardado, vuelve al estado anterior y lo dice', async () => {
    const fixture = await render();
    const toggle = fixture.nativeElement.querySelector('input[role="switch"]') as HTMLInputElement;
    toggle.checked = false;
    toggle.dispatchEvent(new Event('change'));
    http.expectOne((r) => r.method === 'PUT').flush(null, { status: 503, statusText: 'x' });
    await fixture.whenStable();
    fixture.detectChanges();

    expect(fixture.componentInstance.showInLeaderboard()).toBe(true);
    expect((fixture.nativeElement.querySelector('input[role="switch"]') as HTMLInputElement).checked).toBe(true);
    expect(fixture.nativeElement.textContent).toContain('No pudimos guardar el cambio');
  });
});
