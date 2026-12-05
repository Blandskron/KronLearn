import { vi } from 'vitest';
import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Router, provideRouter } from '@angular/router';
import { DetectPage } from './detect.page';
import { learnerProfile } from '../profile.testing';

const SCENARIOS = [1, 2, 3].map((n) => ({
  id: `s${n}`,
  order_index: n,
  title: `Pregunta ${n}`,
  description: `Descripción ${n}`,
  option_a: `Teórica ${n}`,
  option_b: `Práctica ${n}`,
  option_c: `Visual ${n}`,
}));

describe('DetectPage · diagnóstico', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [DetectPage],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    http = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(DetectPage);
    fixture.detectChanges();
    http.expectOne((r) => r.url.endsWith('/profile/me/diagnostic')).flush({ status: 'draft', scenarios: [...SCENARIOS].reverse() });
    await fixture.whenStable();
    fixture.detectChanges();
    return fixture;
  }

  it('presenta cada pregunta como un grupo de opciones con progreso accesible', async () => {
    const fixture = await render();
    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('legend')?.textContent).toContain('Pregunta 1 de 3');
    expect(el.querySelectorAll('input[type="radio"]').length).toBe(3);
    expect(el.querySelector('[role="progressbar"]')?.getAttribute('aria-valuetext')).toBe('Pregunta 1 de 3');
  });

  it('exige una respuesta, permite volver atrás y envía todas en orden', async () => {
    const fixture = await render();
    const page = fixture.componentInstance;
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);

    page.next();
    expect(page.errorMessage()).toContain('Elige una opción');
    page.choose('A');
    page.next();
    page.choose('B');
    page.back();
    expect(page.currentAnswer()).toBe('A');
    page.next();
    page.next();
    page.choose('C');
    page.next();

    const req = http.expectOne((r) => r.url.endsWith('/profile/answers'));
    expect(req.request.body).toEqual({
      answers: [
        { scenario_id: 's1', selected_option: 'A' },
        { scenario_id: 's2', selected_option: 'B' },
        { scenario_id: 's3', selected_option: 'C' },
      ],
    });
    req.flush({ learner_profile: learnerProfile(), diagnostic_summary: 'ok', recommended_starting_focus: [] });
    await fixture.whenStable();
    expect(navigate).toHaveBeenCalledWith('/profile/finalize');
  });

  it('si el envío falla, conserva las respuestas y lo dice', async () => {
    const fixture = await render();
    const page = fixture.componentInstance;
    for (const option of ['A', 'A', 'A'] as const) {
      page.choose(option);
      page.next();
    }
    http.expectOne((r) => r.url.endsWith('/profile/answers')).flush({}, { status: 503, statusText: 'x' });
    await fixture.whenStable();
    expect(page.errorMessage()).toContain('no se perdieron');
    expect(Object.keys(page.answers())).toHaveLength(3);
  });
});
