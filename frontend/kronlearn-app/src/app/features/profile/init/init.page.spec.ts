import { vi } from 'vitest';
import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Router, provideRouter } from '@angular/router';
import { InitPage } from './init.page';
import { learnerProfile } from '../profile.testing';

const NOTICE = {
  policy_version: '2026.12.2',
  controller: 'KronLearn',
  contact_email: null,
  purposes: [
    { id: 'educational_profiling', title: 'Perfilamiento educativo', description: 'Personaliza tu ruta.', legal_basis: 'consent', required: true },
    { id: 'ai_external_processing', title: 'IA externa', description: 'Proveedores externos.', legal_basis: 'consent', required: false },
    { id: 'affective_coaching', title: 'Acompañamiento emocional', description: 'Estado emocional.', legal_basis: 'explicit_consent', required: false },
  ],
  rights: [],
};

describe('InitPage · onboarding', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [InitPage],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    http = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(InitPage);
    fixture.detectChanges();
    http.expectOne((r) => r.url.endsWith('/privacy/notice')).flush(NOTICE);
    await fixture.whenStable();
    fixture.detectChanges();
    return fixture;
  }

  function fill(fixture: Awaited<ReturnType<typeof render>>, overrides: Record<string, unknown> = {}) {
    fixture.componentInstance.form.patchValue({ target_topic: 'SQL', age: 30, consent_profiling: true, ...overrides });
  }

  it('cada campo tiene su etiqueta y los consentimientos se describen', async () => {
    const fixture = await render();
    const el: HTMLElement = fixture.nativeElement;
    for (const id of ['topic', 'goal', 'level', 'pace', 'age', 'language', 'country']) {
      expect(el.querySelector(`label[for="${id}"]`), id).not.toBeNull();
    }
    expect(el.querySelectorAll('fieldset input[type="checkbox"]').length).toBe(3);
    expect(el.textContent).toContain('Perfilamiento educativo');
  });

  it('sin el consentimiento obligatorio no envía nada y lo explica', async () => {
    const fixture = await render();
    fill(fixture, { consent_profiling: false });
    await fixture.componentInstance.submit();
    fixture.detectChanges();
    http.expectNone((r) => r.url.includes('/consents') || r.url.includes('/profile/init'));
    expect(fixture.nativeElement.textContent).toContain('Este consentimiento es necesario');
  });

  it('registra los consentimientos elegidos, crea el perfil y pasa al diagnóstico', async () => {
    const fixture = await render();
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
    fill(fixture, { consent_affective_coaching: true });
    const done = fixture.componentInstance.submit();

    const first = http.expectOne((r) => r.url.endsWith('/privacy/consents'));
    expect(first.request.body).toEqual({ purpose: 'educational_profiling', policy_version: '2026.12.2' });
    first.flush({});
    await new Promise((r) => setTimeout(r));
    const second = http.expectOne((r) => r.url.endsWith('/privacy/consents'));
    expect(second.request.body.purpose).toBe('affective_coaching');
    second.flush({});
    await new Promise((r) => setTimeout(r));
    const init = http.expectOne((r) => r.url.endsWith('/profile/init'));
    expect(init.request.body).toMatchObject({ target_topic: 'SQL', age: 30 });
    expect(init.request.body.user_ref).toBeUndefined();
    init.flush({ learner_profile: learnerProfile({ status: 'draft' }), scenarios: [] });
    await done;
    expect(navigate).toHaveBeenCalledWith('/profile/detect');
  });

  it('bajo la edad mínima muestra el motivo; con perfil existente pide confirmar el reinicio', async () => {
    const fixture = await render();
    fill(fixture, { age: 12 });
    let done = fixture.componentInstance.submit();
    http.expectOne((r) => r.url.endsWith('/privacy/consents')).flush({});
    await new Promise((r) => setTimeout(r));
    http
      .expectOne((r) => r.url.endsWith('/profile/init'))
      .flush({ detail: { code: 'minimum_age' } }, { status: 403, statusText: 'Forbidden' });
    await done;
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[role="alert"]')?.textContent).toContain('14 años');

    fill(fixture, { age: 30 });
    done = fixture.componentInstance.submit();
    http.expectOne((r) => r.url.endsWith('/privacy/consents')).flush({});
    await new Promise((r) => setTimeout(r));
    http
      .expectOne((r) => r.url.endsWith('/profile/init'))
      .flush({ detail: { code: 'profile_exists' } }, { status: 409, statusText: 'Conflict' });
    await done;
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[role="alertdialog"]')).not.toBeNull();

    fixture.componentInstance.confirmAndRestart();
    http.expectOne((r) => r.url.endsWith('/privacy/consents')).flush({});
    await new Promise((r) => setTimeout(r));
    http.expectOne((r) => r.url.endsWith('/profile/init?restart=true')).flush({
      learner_profile: learnerProfile({ status: 'draft' }),
      scenarios: [],
    });
  });
});
