import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, Router, convertToParamMap, provideRouter } from '@angular/router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { tokenStore } from '../../../core/auth/token.store';
import { ProfileStore } from '../../profile/profile.store';
import { CursosApi, EvaluacionResponse, Pregunta, cursoDesdeArbol } from '../cursos.api';
import { PreguntasPage } from './preguntas.page';

async function setup(
  pendingRoute: string | null,
  api: Partial<Record<'getPreguntas' | 'enviarEvaluacion' | 'getCursos', unknown>> = {}
) {
  tokenStore().set({ accessToken: 'header.payload.sig' });
  const cursosApi = {
    getPreguntas: vi.fn().mockResolvedValue([]),
    enviarEvaluacion: vi.fn(),
    getCursos: vi.fn().mockResolvedValue([]),
    ...api,
  };
  await TestBed.configureTestingModule({
    imports: [PreguntasPage],
    providers: [
      provideHttpClient(),
      provideRouter([]),
      { provide: ActivatedRoute, useValue: { snapshot: { paramMap: convertToParamMap({ id: 'lvl-1' }) } } },
      { provide: CursosApi, useValue: cursosApi },
      { provide: ProfileStore, useValue: { pendingRoute: vi.fn().mockResolvedValue(pendingRoute) } },
    ],
  }).compileComponents();
  const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
  const fixture = TestBed.createComponent(PreguntasPage);
  fixture.detectChanges();
  await fixture.whenStable();
  return { cursosApi, navigate, fixture };
}

describe('PreguntasPage · onboarding de perfil', () => {
  afterEach(() => tokenStore().set({ accessToken: null }));

  it('con el perfil diagnosticado carga las preguntas del nivel sin segmento', async () => {
    const { cursosApi, navigate } = await setup(null);
    expect(cursosApi.getPreguntas).toHaveBeenCalledWith('lvl-1');
    expect(navigate).not.toHaveBeenCalled();
  });

  it('con el diagnóstico pendiente lo retoma en vez de mostrar preguntas', async () => {
    const { cursosApi, navigate } = await setup('/profile/detect');
    expect(navigate).toHaveBeenCalledWith(['/profile/detect']);
    expect(cursosApi.getPreguntas).not.toHaveBeenCalled();
  });
});

const PREGUNTAS: Pregunta[] = [
  { id: 'q1', pregunta: '¿Qué hace SELECT?', competencia: 'Evaluación de Nivel', respuesta_a: 'Lee filas', respuesta_b: 'Borra', respuesta_c: 'Crea', respuesta_d: 'Nada' },
  { id: 'q2', pregunta: '¿Qué hace WHERE?', competencia: 'Evaluación de Nivel', respuesta_a: 'Filtra', respuesta_b: 'Ordena', respuesta_c: 'Agrupa', respuesta_d: 'Une' },
];

const REPROBADO: EvaluacionResponse = {
  level_id: 'lvl-1', course_id: 'c-1', score: 50, threshold: 70, passed: false, course_completed: false,
  feedback: 'Obtuviste 50.0% (requerido: 70.0%).', certificate_code: null, certifiable: true,
  question_results: [
    { question_id: 'q1', correct: true, explanation: '' },
    { question_id: 'q2', correct: false, explanation: 'WHERE filtra filas según una condición.' },
  ],
};

async function responderTodo(fixture: { componentInstance: PreguntasPage; detectChanges: () => void; whenStable: () => Promise<unknown> }) {
  const page = fixture.componentInstance;
  page.seleccionar('q1', 'A');
  page.seleccionar('q2', 'B');
  await page.enviar();
  fixture.detectChanges();
  await fixture.whenStable();
}

describe('PreguntasPage · integridad del resultado (auditoría learning-paths, Ciclo 0)', () => {
  afterEach(() => {
    tokenStore().set({ accessToken: null });
    TestBed.resetTestingModule();
  });

  it('al reprobar muestra solo datos del servidor, sin pista previa ni cifras inventadas', async () => {
    localStorage.setItem('last_evaluation', '{"score":68}');
    const { fixture, cursosApi } = await setup(null, {
      getPreguntas: vi.fn().mockResolvedValue(PREGUNTAS),
      enviarEvaluacion: vi.fn().mockResolvedValue(REPROBADO),
    });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).not.toContain('pista');
    expect(localStorage.getItem('last_evaluation')).toBeNull();

    await responderTodo(fixture);
    expect(cursosApi.enviarEvaluacion).toHaveBeenCalledWith({
      nivel_id: 'lvl-1',
      respuestas: [{ pregunta_id: 'q1', seleccionada: 'A' }, { pregunta_id: 'q2', seleccionada: 'B' }],
    });
    const dialog: HTMLElement = fixture.nativeElement.querySelector('[role="dialog"]');
    expect(dialog.getAttribute('aria-modal')).toBe('true');
    expect(dialog.textContent).toContain('50%');
    expect(dialog.textContent).toContain('Respondiste bien 1 de 2 preguntas');
    expect(dialog.textContent).toContain('¿Qué hace WHERE?');
    expect(dialog.textContent).toContain('WHERE filtra filas según una condición.');
    expect(dialog.textContent).not.toContain('¿Qué hace SELECT?');
    for (const inventado of ['promedio del grupo', 'asistencia', 'probabilidad', 'micro-actividades']) {
      expect(dialog.textContent).not.toContain(inventado);
    }
    expect(localStorage.getItem('last_evaluation')).toBeNull();
  });

  it('"Repasar la lección" lleva al workspace del curso evaluado', async () => {
    const { fixture, navigate } = await setup(null, {
      getPreguntas: vi.fn().mockResolvedValue(PREGUNTAS),
      enviarEvaluacion: vi.fn().mockResolvedValue(REPROBADO),
    });
    await responderTodo(fixture);
    fixture.componentInstance.reviewLesson();
    expect(navigate).toHaveBeenCalledWith(['/cursos', 'c-1', 'workspace'], { queryParams: { nivel: 'lvl-1' } });
  });

  it('un nivel bloqueado muestra el motivo del servidor en lugar de "no hay preguntas"', async () => {
    const locked = new HttpErrorResponse({
      status: 403,
      error: { detail: { code: 'level_locked', message: 'Nivel bloqueado: completa los niveles anteriores primero' } },
    });
    const { fixture } = await setup(null, { getPreguntas: vi.fn().mockRejectedValue(locked) });
    fixture.detectChanges();
    const alert: HTMLElement = fixture.nativeElement.querySelector('[role="alert"]');
    expect(alert.textContent).toContain('Nivel bloqueado: completa los niveles anteriores primero');
    expect(fixture.nativeElement.textContent).not.toContain('No hay preguntas disponibles');
  });

  it('el enfriamiento entre intentos se explica con el mensaje del servidor', async () => {
    const cooldown = new HttpErrorResponse({
      status: 429,
      error: { detail: { code: 'attempt_cooldown', message: 'Ya usaste tus 3 intentos de esta hora para este nivel.' } },
    });
    const { fixture } = await setup(null, {
      getPreguntas: vi.fn().mockResolvedValue(PREGUNTAS),
      enviarEvaluacion: vi.fn().mockRejectedValue(cooldown),
    });
    await responderTodo(fixture);
    const alert: HTMLElement = fixture.nativeElement.querySelector('[role="alert"]');
    expect(alert.textContent).toContain('Ya usaste tus 3 intentos de esta hora para este nivel.');
    // Esperar es la única salida: no se ofrece "Reintentar" y las respuestas se conservan.
    expect(alert.textContent).not.toContain('Reintentar');
    expect(fixture.componentInstance.respuestas()).toEqual({ q1: 'A', q2: 'B' });
    expect(fixture.nativeElement.querySelector('[role="dialog"]')).toBeNull();
  });
});


describe('PreguntasPage · cuestionario accesible (auditoría learning-paths, Ciclo 4)', () => {
  afterEach(() => {
    tokenStore().set({ accessToken: null });
    TestBed.resetTestingModule();
  });

  const CURSO = cursoDesdeArbol({
    schema_version: '1.0.0', course_id: 'c-1', topic: 'SQL', title: 'SQL práctico', description: '', source: 'blueprint',
    certifiable: true, completed: false, completed_at: null, certificate_code: null,
    levels: [{ id: 'lvl-1', order_index: 3, title: 'Filtros', passing_threshold: 70, state: 'available', best_score: null }],
  });

  it('cada pregunta es un grupo de radios con enunciado como leyenda y progreso visible', async () => {
    const { fixture } = await setup(null, {
      getPreguntas: vi.fn().mockResolvedValue(PREGUNTAS),
      getCursos: vi.fn().mockResolvedValue([CURSO]),
    });
    fixture.detectChanges();
    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('h1')?.textContent).toContain('Lección 3: Filtros');
    expect(el.querySelector('legend')?.textContent).toContain('Pregunta 1 de 2');
    expect(el.querySelector('legend')?.textContent).toContain('¿Qué hace SELECT?');
    const group = el.querySelector('[role="radiogroup"]')!;
    expect(group.getAttribute('aria-labelledby')).toBe('kl-quiz-prompt');
    const radios = Array.from(group.querySelectorAll<HTMLInputElement>('input[type="radio"]'));
    expect(radios.map((r) => r.closest('label')?.textContent?.trim())).toEqual(['Lee filas', 'Borra', 'Crea', 'Nada']);
    expect(new Set(radios.map((r) => r.name)).size).toBe(1);
    expect(el.querySelector('[role="progressbar"]')?.getAttribute('aria-valuenow')).toBe('0');
    expect(el.querySelector('a[href="/cursos/c-1/workspace"]')?.textContent).toContain('Volver al curso');
  });

  it('avanzar sin responder muestra el error junto a la pregunta; se puede volver atrás', async () => {
    const { fixture } = await setup(null, { getPreguntas: vi.fn().mockResolvedValue(PREGUNTAS) });
    const page = fixture.componentInstance;
    fixture.detectChanges();

    page.siguiente();
    fixture.detectChanges();
    const error: HTMLElement = fixture.nativeElement.querySelector('#kl-quiz-error');
    expect(error.getAttribute('role')).toBe('alert');
    expect(error.textContent).toContain('Elige una respuesta para continuar.');
    expect(fixture.nativeElement.querySelector('fieldset').getAttribute('aria-describedby')).toBe('kl-quiz-error');
    expect(page.indice()).toBe(0);

    const radio: HTMLInputElement = fixture.nativeElement.querySelector('input[value="A"]');
    radio.click();
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('#kl-quiz-error')).toBeNull();
    page.siguiente();
    fixture.detectChanges();
    expect(page.indice()).toBe(1);
    expect(fixture.nativeElement.querySelector('[role="progressbar"]').getAttribute('aria-valuenow')).toBe('50');

    page.anterior();
    fixture.detectChanges();
    expect(page.indice()).toBe(0);
    expect((fixture.nativeElement.querySelector('input[value="A"]') as HTMLInputElement).checked).toBe(true);
  });

  it('al aprobar el resultado se muestra en pantalla (sin ir a otra URL) y "Continuar" vuelve al workspace', async () => {
    const aprobado: EvaluacionResponse = {
      ...REPROBADO, score: 100, passed: true, feedback: '¡Nivel superado con 100.0%!',
      question_results: [{ question_id: 'q1', correct: true, explanation: '' }, { question_id: 'q2', correct: true, explanation: '' }],
    };
    const { fixture, navigate } = await setup(null, {
      getPreguntas: vi.fn().mockResolvedValue(PREGUNTAS),
      enviarEvaluacion: vi.fn().mockResolvedValue(aprobado),
    });
    await responderTodo(fixture);
    expect(navigate).not.toHaveBeenCalled();
    const dialog: HTMLElement = fixture.nativeElement.querySelector('[role="dialog"]');
    expect(dialog.querySelector('h2')?.textContent).toContain('Nivel aprobado');
    expect(dialog.textContent).toContain('Respondiste bien 2 de 2 preguntas');
    expect(dialog.textContent).not.toContain('Preguntas para repasar');

    fixture.componentInstance.continueCourse();
    expect(navigate).toHaveBeenCalledWith(['/cursos', 'c-1', 'workspace']);
  });

  it('al completar el curso celebra y abre el certificado sin poner el código en la URL', async () => {
    const final: EvaluacionResponse = {
      ...REPROBADO, score: 100, passed: true, course_completed: true, certificate_code: 'CERT-2026-SQL',
      feedback: '¡Nivel superado!',
      question_results: [{ question_id: 'q1', correct: true, explanation: '' }, { question_id: 'q2', correct: true, explanation: '' }],
    };
    const { fixture, navigate } = await setup(null, {
      getPreguntas: vi.fn().mockResolvedValue(PREGUNTAS),
      enviarEvaluacion: vi.fn().mockResolvedValue(final),
    });
    await responderTodo(fixture);
    const dialog: HTMLElement = fixture.nativeElement.querySelector('[role="dialog"]');
    expect(dialog.querySelector('h2')?.textContent).toContain('¡Completaste el curso!');
    expect(dialog.textContent).toContain('Tu certificado ya está disponible.');
    const buttons = Array.from(dialog.querySelectorAll('button')).map((b) => b.textContent?.trim());
    expect(buttons).toContain('Ver mi certificado');

    fixture.componentInstance.openCertificate('CERT-2026-SQL');
    expect(navigate).toHaveBeenCalledWith(['/certificates/preview'], { state: { code: 'CERT-2026-SQL' } });
  });

  it('un error de red al enviar ofrece reintentar con las mismas respuestas', async () => {
    const enviar = vi.fn().mockRejectedValueOnce(new HttpErrorResponse({ status: 503 })).mockResolvedValueOnce(REPROBADO);
    const { fixture } = await setup(null, { getPreguntas: vi.fn().mockResolvedValue(PREGUNTAS), enviarEvaluacion: enviar });
    await responderTodo(fixture);
    const retry = Array.from(fixture.nativeElement.querySelectorAll('button') as NodeListOf<HTMLButtonElement>).find(
      (b) => b.textContent?.trim() === 'Reintentar'
    )!;
    expect(retry).toBeTruthy();
    retry.click();
    await new Promise((resolve) => setTimeout(resolve));
    await fixture.whenStable();
    fixture.detectChanges();
    expect(enviar).toHaveBeenCalledTimes(2);
    expect(enviar.mock.calls[1][0]).toEqual(enviar.mock.calls[0][0]);
    expect(fixture.nativeElement.querySelector('[role="dialog"]')).not.toBeNull();
  });
});
