import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CursosApi, cursoDesdeArbol } from '../cursos.api';
import { ListPage } from './list.page';

const curso = (id: string, title: string, overrides: Partial<Parameters<typeof cursoDesdeArbol>[0]> = {}) =>
  cursoDesdeArbol({
    schema_version: '1.0.0', course_id: id, topic: 'SQL', title, description: 'Consultas', source: 'blueprint',
    certifiable: true, completed: false, completed_at: null, certificate_code: null,
    levels: [
      { id: `${id}-1`, order_index: 1, title: 'SELECT', passing_threshold: 70, state: 'passed', best_score: 90 },
      { id: `${id}-2`, order_index: 2, title: 'WHERE', passing_threshold: 70, state: 'available', best_score: null },
    ],
    ...overrides,
  });

async function render(getCursos: ReturnType<typeof vi.fn>) {
  await TestBed.configureTestingModule({
    imports: [ListPage],
    providers: [provideRouter([]), { provide: CursosApi, useValue: { getCursos } }],
  }).compileComponents();
  const fixture = TestBed.createComponent(ListPage);
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  return fixture;
}

describe('ListPage · Mis cursos (auditoría learning-paths, Ciclo 4)', () => {
  afterEach(() => TestBed.resetTestingModule());

  it('cada curso es un enlace al workspace con su avance, sin recalcular estados', async () => {
    const fixture = await render(
      vi.fn().mockResolvedValue([
        curso('c1', 'SQL práctico'),
        curso('c2', 'SQL de práctica', { source: 'authoring', certifiable: false }),
      ])
    );
    const el: HTMLElement = fixture.nativeElement;
    const links = Array.from(el.querySelectorAll<HTMLAnchorElement>('a.kl-course__link'));
    expect(links.map((a) => [a.textContent?.trim(), a.getAttribute('href')])).toEqual([
      ['SQL práctico', '/cursos/c1/workspace'],
      ['SQL de práctica', '/cursos/c2/workspace'],
    ]);
    const first = el.querySelectorAll('li.kl-course')[0] as HTMLElement;
    expect(first.textContent).toContain('En curso');
    expect(first.textContent).toContain('Sigue con Lección 2: WHERE');
    expect(first.querySelector('[role="progressbar"]')?.getAttribute('aria-valuenow')).toBe('50');
    expect(el.querySelectorAll('li.kl-course')[1].textContent).toContain('Práctica · sin certificado');
    // Sin botones ni clics en tarjetas: un único control por curso
    expect(el.querySelectorAll('li.kl-course button').length).toBe(0);
  });

  it('un error se muestra con Reintentar y vuelve a cargar', async () => {
    const getCursos = vi.fn().mockRejectedValueOnce(new Error('down')).mockResolvedValueOnce([curso('c1', 'SQL práctico')]);
    const fixture = await render(getCursos);
    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('[role="alert"]')?.textContent).toContain('No pudimos cargar tus cursos');
    (Array.from(el.querySelectorAll('button')).find((b) => b.textContent?.trim() === 'Reintentar') as HTMLButtonElement).click();
    await new Promise((resolve) => setTimeout(resolve));
    await fixture.whenStable();
    fixture.detectChanges();
    expect(getCursos).toHaveBeenCalledTimes(2);
    expect(el.querySelector('a.kl-course__link')?.textContent).toContain('SQL práctico');
  });

  it('sin cursos muestra un estado vacío explicado', async () => {
    const fixture = await render(vi.fn().mockResolvedValue([]));
    expect(fixture.nativeElement.textContent).toContain('Todavía no tienes cursos');
  });
});
