import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';
import { CertificatesApi } from '../certificates/certificates.api';
import { CursosApi, Curso, cursoDesdeArbol } from '../cursos/cursos.api';
import { ToastService } from '../../shared/services/toast.service';
import { MisCertificacionesPage } from './mis-certificaciones.page';

function curso(id: string, title: string, overrides: Partial<Parameters<typeof cursoDesdeArbol>[0]>): Curso {
  return cursoDesdeArbol({
    schema_version: '1.0.0', course_id: id, topic: 'SQL', title, description: '', source: 'blueprint',
    certifiable: true, completed: true, completed_at: '2026-12-05T00:00:00Z', certificate_code: null,
    levels: [{ id: `${id}-l1`, order_index: 1, title: 'Nivel', passing_threshold: 70, state: 'passed', best_score: 100 }],
    ...overrides,
  });
}

async function setup(cursos: Curso[]) {
  const toast = { error: vi.fn(), success: vi.fn(), show: vi.fn() };
  await TestBed.configureTestingModule({
    imports: [MisCertificacionesPage],
    providers: [
      provideRouter([]),
      { provide: CursosApi, useValue: { getCursos: vi.fn().mockResolvedValue(cursos) } },
      { provide: CertificatesApi, useValue: { getByUser: () => of([]), download: vi.fn() } },
      { provide: ToastService, useValue: toast },
    ],
  }).compileComponents();
  const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
  const fixture = TestBed.createComponent(MisCertificacionesPage);
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  return { page: fixture.componentInstance, fixture, navigate, toast };
}

describe('MisCertificacionesPage · certificado por código (Ciclo 1)', () => {
  it('abre el diploma con el certificate_code del curso, sin emparejar por título', async () => {
    const { page, navigate } = await setup([curso('c1', 'Mismo título', { certificate_code: 'CERT-1' }), curso('c2', 'Mismo título', {})]);
    page.verDiploma('c1');
    expect(navigate).toHaveBeenCalledWith(['/certificates/preview'], { state: { code: 'CERT-1' } });
  });

  it('explica cuándo no hay certificado: pendiente o curso de práctica', async () => {
    const { page, toast, fixture } = await setup([
      curso('c1', 'Pendiente', {}),
      curso('c2', 'Práctica', { source: 'authoring', certifiable: false }),
    ]);
    page.verDiploma('c1');
    expect(toast.error).toHaveBeenLastCalledWith(expect.stringContaining('todavía no está emitido'));
    page.verDiploma('c2');
    expect(toast.error).toHaveBeenLastCalledWith('Este es un curso de práctica: no emite certificado.');
    expect(fixture.nativeElement.textContent).toContain('Curso de práctica: sin certificado');
    expect(fixture.nativeElement.querySelector('.cert-diploma-btn')).toBeNull();
  });

  it('distingue el curso de práctica por preguntas de respaldo (no se pudieron generar)', async () => {
    const { page, toast, fixture } = await setup([
      curso('c3', 'Respaldo', { question_source: 'template', certifiable: false }),
    ]);
    page.verDiploma('c3');
    expect(toast.error).toHaveBeenLastCalledWith(expect.stringContaining('preguntas de este curso son de respaldo'));
    expect(fixture.nativeElement.textContent).toContain('Preguntas de respaldo: curso de práctica sin certificado');
  });
});
