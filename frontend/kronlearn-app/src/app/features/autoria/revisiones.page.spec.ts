import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CatalogApi, CertificateReview } from '../cursos/catalog.api';
import { RevisionesPage } from './revisiones.page';

const REVIEW: CertificateReview = {
  id: 'rev-1', course_id: 'c-1', catalog_course_id: 'cat-1', course_title: 'SQL certificable',
  student_name: 'Grace Hopper', average_score: 92.5, status: 'pending', note: '',
  requested_at: '2026-12-06T10:00:00Z', decided_at: null, certificate_code: null,
};

async function render(api: Record<string, ReturnType<typeof vi.fn>>) {
  await TestBed.configureTestingModule({
    imports: [RevisionesPage],
    providers: [provideRouter([]), { provide: CatalogApi, useValue: { listReviews: vi.fn().mockResolvedValue([REVIEW]), ...api } }],
  }).compileComponents();
  const fixture = TestBed.createComponent(RevisionesPage);
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, page: fixture.componentInstance, el: fixture.nativeElement as HTMLElement };
}

describe('RevisionesPage · certificados del catálogo (auditoría learning-paths, Ciclo 5)', () => {
  afterEach(() => TestBed.resetTestingModule());

  it('rechazar exige un comentario; aprobar emite y retira la revisión de la lista', async () => {
    const reject = vi.fn();
    const approve = vi.fn().mockResolvedValue({ ...REVIEW, status: 'approved', certificate_code: 'CERT-1' });
    const { fixture, page, el } = await render({ rejectReview: reject, approveReview: approve });
    expect(el.querySelector('h2')?.textContent).toContain('Grace Hopper · SQL certificable');

    await page.rechazar(REVIEW);
    fixture.detectChanges();
    expect(reject).not.toHaveBeenCalled();
    expect(el.querySelector('[role="alert"]')?.textContent).toContain('explica qué debe mejorar');

    page.notas['rev-1'] = 'Buen trabajo';
    await page.aprobar(REVIEW);
    fixture.detectChanges();
    expect(approve).toHaveBeenCalledWith('rev-1', 'Buen trabajo');
    expect(page.reviews()).toEqual([]);
    expect(el.querySelector('[role="status"]')?.textContent).toContain('Certificado de Grace Hopper aprobado.');
  });

  it('cambia de lista con los filtros', async () => {
    const listReviews = vi.fn().mockResolvedValue([]);
    const { page } = await render({ listReviews });
    page.filtrar('rejected');
    await Promise.resolve();
    expect(listReviews).toHaveBeenLastCalledWith('rejected');
  });
});
