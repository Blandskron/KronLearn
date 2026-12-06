import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse } from '@angular/common/http';
import { Router, provideRouter } from '@angular/router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CatalogApi, CatalogCourse } from '../catalog.api';
import { cursoDesdeArbol } from '../cursos.api';
import { CatalogoPage } from './catalogo.page';

const COURSE: CatalogCourse = {
  id: 'cat-1', topic: 'SQL', title: 'SQL práctico', description: 'Consultas', version: 2,
  levels: ['SELECT', 'WHERE'], certifiable: false, enrolled: false, course_id: null,
};

async function render(api: Record<string, ReturnType<typeof vi.fn>>) {
  await TestBed.configureTestingModule({
    imports: [CatalogoPage],
    providers: [provideRouter([]), { provide: CatalogApi, useValue: { listPublished: vi.fn().mockResolvedValue([COURSE]), ...api } }],
  }).compileComponents();
  const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
  const fixture = TestBed.createComponent(CatalogoPage);
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, page: fixture.componentInstance, el: fixture.nativeElement as HTMLElement, navigate };
}

describe('CatalogoPage · catálogo para estudiantes (auditoría learning-paths, Ciclo 5)', () => {
  afterEach(() => TestBed.resetTestingModule());

  it('inscribirse lleva al workspace de la copia propia del curso', async () => {
    const tree = cursoDesdeArbol({
      schema_version: '1.0.0', course_id: 'mine-1', topic: 'SQL', title: 'SQL práctico', description: '', source: 'catalog',
      certifiable: false, completed: false, completed_at: null, certificate_code: null, levels: [],
    });
    const enroll = vi.fn().mockResolvedValue(tree);
    const { el, navigate } = await render({ enroll });
    expect(el.textContent).toContain('SQL · 2 lecciones · versión 2');
    expect(el.textContent).toContain('Práctica · sin certificado');
    const btn = Array.from(el.querySelectorAll('button')).find((b) => b.textContent?.includes('Inscribirme'))!;
    expect(btn.getAttribute('aria-describedby')).toBe('cat-cat-1');
    btn.click();
    await new Promise((r) => setTimeout(r));
    expect(enroll).toHaveBeenCalledWith('cat-1');
    expect(navigate).toHaveBeenCalledWith(['/cursos', 'mine-1', 'workspace']);
  });

  it('si ya está inscrito ofrece ir al curso y un curso retirado se explica', async () => {
    const enrolled = { ...COURSE, id: 'cat-2', title: 'Otro', enrolled: true, course_id: 'mine-2' };
    const enroll = vi.fn().mockRejectedValue(
      new HttpErrorResponse({ status: 409, error: { detail: { code: 'catalog_not_available', message: 'Este curso no está disponible para inscribirse' } } })
    );
    const { fixture, page, el } = await render({ listPublished: vi.fn().mockResolvedValue([COURSE, enrolled]), enroll });
    expect(el.querySelector('a[href="/cursos/mine-2/workspace"]')?.textContent).toContain('Ir al curso');
    await page.enroll(COURSE);
    fixture.detectChanges();
    expect(el.querySelector('[role="alert"]')?.textContent).toContain('no está disponible');
  });
});
