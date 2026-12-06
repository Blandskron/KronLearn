import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, Router, convertToParamMap, provideRouter } from '@angular/router';
import { describe, expect, it, vi } from 'vitest';
import { ActivitiesApi, CourseActivity } from '../activities.api';
import { CursosApi, Curso, cursoDesdeArbol } from '../cursos.api';
import { CourseWorkspacePage } from './workspace.page';

describe('CourseWorkspacePage', () => {
  it('resuelve cursos por UUID, carga Markdown real desde ActivitiesApi y guarda progreso en la nube', async () => {
    const courseUuid = 'acc3eb88-8653-4713-9665-b3626c654dbf';
    const levelUuid = 'bbdca1e5-377e-4cb8-a082-e60ea6cd3be2';
    // Se arma desde el contrato real de learning-paths (`GET /levels/me`).
    const mockCourse: Curso = cursoDesdeArbol({
      schema_version: '1.0.0',
      course_id: courseUuid,
      topic: 'Arquitectura Cloud',
      title: 'Ruta Personalizada: Arquitectura Cloud',
      description: 'Microservicios y observabilidad',
      source: 'blueprint',
      certifiable: true,
      completed: false,
      completed_at: null,
      certificate_code: null,
      levels: [
        { id: levelUuid, order_index: 1, title: 'Lección 1: Fundamentos', passing_threshold: 70, state: 'available', best_score: null },
      ],
    });
    const mockActivity: CourseActivity = {
      id: 'act-uuid-1',
      level_id: levelUuid,
      course_id: courseUuid,
      topic: 'Arquitectura Cloud',
      title: 'Lección 1: Fundamentos',
      kind: 'lesson',
      instructions: 'Lee la guía práctica',
      content_markdown: '# Contenido real desde activities-service\n\nTexto académico verificado.',
      estimated_minutes: 25,
      metadata: { order_index: 1 },
      created_at: new Date().toISOString(),
      my_progress: {
        id: 'prog-1',
        user_ref: '1',
        activity_id: 'act-uuid-1',
        progress_ratio: 50,
        artifacts: {},
        notes: 'Nota previa en la nube',
        updated_at: new Date().toISOString(),
      },
    };

    const cursosApiMock = {
      getCursos: vi.fn().mockResolvedValue([mockCourse]),
    };
    const activitiesApiMock = {
      listByCourse: vi.fn().mockResolvedValue([mockActivity]),
      saveProgress: vi.fn().mockResolvedValue({
        ...mockActivity.my_progress!,
        progress_ratio: 100,
        notes: 'Nota previa en la nube',
      }),
    };

    await TestBed.configureTestingModule({
      imports: [CourseWorkspacePage],
      providers: [
        provideHttpClient(),
        provideRouter([]),
        {
          provide: ActivatedRoute,
          useValue: { snapshot: { paramMap: convertToParamMap({ id: courseUuid }) } },
        },
        { provide: CursosApi, useValue: cursosApiMock },
        { provide: ActivitiesApi, useValue: activitiesApiMock },
      ],
    }).compileComponents();

    const fixture = TestBed.createComponent(CourseWorkspacePage);
    const comp = fixture.componentInstance;
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    expect(comp.curso()?.id).toBe(courseUuid);
    expect(activitiesApiMock.listByCourse).toHaveBeenCalledWith(courseUuid);
    expect(comp.lessonMarkdown()).toContain('Contenido real desde activities-service');
    expect(comp.personalNotes).toBe('Nota previa en la nube');
    expect(comp.noteSyncState()).toBe('saved_cloud');

    await comp.markActivityCompleted(mockActivity);
    expect(activitiesApiMock.saveProgress).toHaveBeenCalledWith(
      'act-uuid-1',
      expect.objectContaining({ progress_ratio: 100 })
    );
    expect(comp.activityCompleted()).toBe(true);
  });
});

describe('CourseWorkspacePage · recorrido único (auditoría learning-paths, Ciclo 4)', () => {
  const tree = (overrides: Partial<Parameters<typeof cursoDesdeArbol>[0]> = {}) =>
    cursoDesdeArbol({
      schema_version: '1.0.0', course_id: 'c1', topic: 'Python', title: 'Python desde cero', description: '',
      source: 'blueprint', certifiable: true, completed: false, completed_at: null, certificate_code: null,
      levels: [
        { id: 'l1', order_index: 1, title: 'Variables', passing_threshold: 70, state: 'passed', best_score: 90 },
        { id: 'l2', order_index: 2, title: 'Bucles', passing_threshold: 70, state: 'available', best_score: null },
        { id: 'l3', order_index: 3, title: 'Funciones', passing_threshold: 70, state: 'locked', best_score: null },
      ],
      ...overrides,
    });

  async function render(curso: Curso, query: Record<string, string> = {}) {
    TestBed.resetTestingModule();
    await TestBed.configureTestingModule({
      imports: [CourseWorkspacePage],
      providers: [
        provideHttpClient(),
        provideRouter([]),
        {
          provide: ActivatedRoute,
          useValue: { snapshot: { paramMap: convertToParamMap({ id: 'c1' }), queryParamMap: convertToParamMap(query) } },
        },
        { provide: CursosApi, useValue: { getCursos: vi.fn().mockResolvedValue([curso]) } },
        { provide: ActivitiesApi, useValue: { listByCourse: vi.fn().mockResolvedValue([]), saveProgress: vi.fn() } },
      ],
    }).compileComponents();
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const fixture = TestBed.createComponent(CourseWorkspacePage);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
    return { fixture, navigate, el: fixture.nativeElement as HTMLElement };
  }

  const botonEvaluar = (el: HTMLElement) =>
    Array.from(el.querySelectorAll('button')).find((b) => /evaluar esta lección/i.test(b.textContent ?? ''))!;

  it('abre la primera lección pendiente y marca el estado de cada una', async () => {
    const { fixture, el } = await render(tree());
    expect(fixture.componentInstance.activeLevel()?.nombre).toBe('Bucles');
    const current = el.querySelector('[aria-current="step"]')!;
    expect(current.textContent).toContain('Bucles');
    const items = Array.from(el.querySelectorAll('.kl-level-item')).map((b) => b.textContent?.replace(/\s+/g, ' ').trim());
    expect(items[0]).toContain('Aprobada');
    expect(items[1]).toContain('Disponible');
    expect(items[2]).toContain('Bloqueada');
    expect(botonEvaluar(el).disabled).toBe(false);
  });

  it('una lección bloqueada explica por qué y no deja evaluarla', async () => {
    const { fixture, el, navigate } = await render(tree());
    fixture.componentInstance.selectLevel(2);
    fixture.detectChanges();
    const reason = el.querySelector('#kl-lock-reason')!;
    expect(reason.textContent).toContain('Aprueba la lección 2 («Bucles») para desbloquear esta evaluación.');
    const boton = botonEvaluar(el);
    expect(boton.disabled).toBe(true);
    expect(boton.getAttribute('aria-describedby')).toBe('kl-lock-reason');
    fixture.componentInstance.openAssessment('l3');
    expect(navigate).not.toHaveBeenCalled();
  });

  it('?nivel= abre la lección a repasar', async () => {
    const { fixture } = await render(tree(), { nivel: 'l1' });
    expect(fixture.componentInstance.activeLevel()?.nombre).toBe('Variables');
  });

  it('un curso completado celebra y ofrece el certificado', async () => {
    const done = tree({
      completed: true,
      certificate_code: 'CERT-1',
      levels: [{ id: 'l1', order_index: 1, title: 'Variables', passing_threshold: 70, state: 'passed', best_score: 90 }],
    });
    const { fixture, el, navigate } = await render(done);
    const banner = el.querySelector('.kl-workspace__done')!;
    expect(banner.querySelector('h2')?.textContent).toContain('¡Completaste este curso!');
    const cert = Array.from(banner.querySelectorAll('button')).find((b) => b.textContent?.includes('Ver mi certificado'))!;
    cert.click();
    expect(navigate).toHaveBeenCalledWith(['/certificates/preview'], { state: { code: 'CERT-1' } });
    expect(fixture.componentInstance.activeLevel()?.nombre).toBe('Variables');
  });
});
