import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { describe, expect, it, vi } from 'vitest';
import { ActivitiesApi, CourseActivity } from '../activities.api';
import { CursosApi, Curso } from '../cursos.api';
import { CourseWorkspacePage } from './workspace.page';

describe('CourseWorkspacePage', () => {
  it('resuelve cursos por UUID, carga Markdown real desde ActivitiesApi y guarda progreso en la nube', async () => {
    const courseUuid = 'acc3eb88-8653-4713-9665-b3626c654dbf';
    const levelUuid = 'bbdca1e5-377e-4cb8-a082-e60ea6cd3be2';
    const mockCourse: Curso = {
      id: courseUuid,
      nombre: 'Ruta Personalizada: Arquitectura Cloud',
      segmento: 'Alfa',
      descripcion: 'Microservicios y observabilidad',
      niveles: [
        {
          id: levelUuid,
          nombre: 'Lección 1: Fundamentos',
          descripcion: null,
          orden: 1,
          superado: false,
          bloqueado: false,
        },
      ],
    };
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
