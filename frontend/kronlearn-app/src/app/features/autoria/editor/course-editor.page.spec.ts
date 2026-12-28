import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse } from '@angular/common/http';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AuthoringCourse, CatalogApi, DraftQuestion } from '../../cursos/catalog.api';
import { CourseEditorPage } from './course-editor.page';

const question = (i: number, key: string | null = 'A'): DraftQuestion => ({
  prompt: `¿Pregunta ${i}?`,
  options: { A: `Correcta ${i}`, B: `Otra ${i}` },
  correct_option: key,
  explanation: `Porque ${i}.`,
});

function course(overrides: Partial<AuthoringCourse> = {}): AuthoringCourse {
  return {
    id: 'cat-1', topic: 'SQL', title: 'SQL práctico', description: '', status: 'draft',
    levels: [{ title: 'SELECT', content_markdown: '', estimated_minutes: 20, learning_objectives: ['Leer filas'], passing_threshold: 70, questions: [question(1, null)] }],
    published_version: null, has_unpublished_changes: false, versions: [], enrollments_total: 0, pending_reviews: 0,
    publish_issues: ['Lección 1: tiene 1 preguntas y necesita al menos 10.'], certifiable_when_published: false,
    updated_at: '2026-12-06T00:00:00Z',
    ...overrides,
  };
}

async function render(api: Partial<Record<keyof CatalogApi, ReturnType<typeof vi.fn>>>) {
  await TestBed.configureTestingModule({
    imports: [CourseEditorPage],
    providers: [
      provideRouter([]),
      { provide: ActivatedRoute, useValue: { snapshot: { paramMap: convertToParamMap({ id: 'cat-1' }) } } },
      { provide: CatalogApi, useValue: { get: vi.fn().mockResolvedValue(course()), ...api } },
    ],
  }).compileComponents();
  const fixture = TestBed.createComponent(CourseEditorPage);
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, page: fixture.componentInstance, el: fixture.nativeElement as HTMLElement };
}

const button = (el: HTMLElement, text: string) =>
  Array.from(el.querySelectorAll('button')).find((b) => b.textContent?.trim() === text) as HTMLButtonElement;

describe('CourseEditorPage · estudio de autoría (auditoría learning-paths, Ciclo 5)', () => {
  afterEach(() => TestBed.resetTestingModule());

  it('muestra lo que falta para publicar y cada pregunta con su respuesta correcta como grupo de radios', async () => {
    const { el } = await render({});
    expect(el.querySelector('#kl-issues-title')?.textContent).toContain('Falta para publicar (1)');
    expect(el.textContent).toContain('Lección 1: tiene 1 preguntas y necesita al menos 10.');
    const key = el.querySelector('.kl-editor__key')!;
    expect(key.querySelector('legend')?.textContent).toContain('Respuesta correcta');
    expect(key.querySelectorAll('input[type="radio"]').length).toBe(4);
    expect(el.querySelector('label[for="q-prompt-0"]')?.textContent).toContain('Enunciado');
    expect(el.querySelector('.kl-editor__level-count')?.textContent).toContain('1/10 preguntas');
  });

  it('agregar lecciones y preguntas, elegir la clave y guardar envía el borrador completo', async () => {
    const save = vi.fn().mockImplementation(async (_id: string, draft) => course({ ...draft, publish_issues: [] }));
    const { fixture, page, el } = await render({ save });

    (el.querySelector('.kl-editor__key input[value="B"]') as HTMLInputElement).click();
    button(el, 'Agregar pregunta').click();
    button(el, 'Agregar lección').click();
    fixture.detectChanges();
    expect(page.selected()).toBe(1);
    expect(page.dirty()).toBe(true);
    expect(el.textContent).toContain('Cambios sin guardar');
    expect(el.querySelector('#kl-issues-title')?.textContent).toContain('Guarda el borrador');

    page.setObjectives(page.draft.levels[1], 'Unir tablas\n\n  Filtrar  ');
    page.draft.levels[1].content_markdown = '# JOIN\n\nUne tablas.';
    page.draft.levels[1].estimated_minutes = 0; // fuera de rango: se ajusta al guardar
    await page.save();
    fixture.detectChanges();
    const sent = save.mock.calls[0][1];
    expect(sent.levels).toHaveLength(2);
    expect(sent.levels[0].questions[0].correct_option).toBe('B');
    expect(sent.levels[0].questions).toHaveLength(2);
    expect(sent.levels[1].learning_objectives).toEqual(['Unir tablas', 'Filtrar']);
    expect(sent.levels[1].content_markdown).toBe('# JOIN\n\nUne tablas.');
    expect(sent.levels[1].estimated_minutes).toBe(20);
    expect(page.dirty()).toBe(false);
    expect(el.querySelector('[role="status"]')?.textContent).toContain('Borrador guardado.');
  });

  it('publicar con pendientes no llama al servidor; sin pendientes publica y explica que los inscritos no cambian', async () => {
    const publish = vi.fn().mockResolvedValue(course({ status: 'published', published_version: 2, publish_issues: [] }));
    const { fixture, page, el } = await render({ publish });
    await page.publish();
    fixture.detectChanges();
    expect(publish).not.toHaveBeenCalled();
    expect(el.querySelector('[role="alert"]')?.textContent).toContain('Todavía no se puede publicar');

    page.course.set(course({ publish_issues: [] }));
    await page.publish();
    fixture.detectChanges();
    expect(publish).toHaveBeenCalledWith('cat-1');
    expect(el.querySelector('[role="status"]')?.textContent).toContain('Publicaste la versión 2');
    expect(el.querySelector('[role="status"]')?.textContent).toContain('conservan la versión que recibieron');
  });

  it('la vista previa muestra la lección como la verá el estudiante y la clave solo si se pide', async () => {
    const { fixture, page, el } = await render({
      get: vi.fn().mockResolvedValue(course({ levels: [{ title: 'SELECT', content_markdown: '# SELECT\n\nLee filas.', estimated_minutes: 30, learning_objectives: [], passing_threshold: 80, questions: [question(1)] }] })),
    });
    page.preview.set(true);
    fixture.detectChanges();
    const preview = el.querySelector('.kl-editor__preview')!;
    expect(preview.querySelector('kl-lesson-renderer')).not.toBeNull(); // la lectura del autor
    expect(preview.querySelector('legend')?.textContent).toContain('¿Pregunta 1?');
    expect(preview.querySelectorAll('input[type="radio"]').length).toBe(2); // C y D vacías no aparecen
    expect(preview.querySelector('.is-key')).toBeNull();
    expect(preview.querySelector('.kl-editor__questions')?.textContent).not.toContain('· correcta');
    (preview.querySelector('input[type="checkbox"]') as HTMLInputElement).click();
    fixture.detectChanges();
    expect(preview.querySelector('.is-key')?.textContent).toContain('Correcta 1');
  });

  it('un error al guardar conserva los cambios y lo explica', async () => {
    const save = vi.fn().mockRejectedValue(new HttpErrorResponse({ status: 503 }));
    const { fixture, page, el } = await render({ save });
    page.addLevel();
    await page.save();
    fixture.detectChanges();
    expect(page.dirty()).toBe(true);
    expect(page.draft.levels).toHaveLength(2);
    expect(el.querySelector('[role="alert"]')?.textContent).toContain('Tus cambios siguen aquí');
  });
});
