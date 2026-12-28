import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { CourseTree, CursosApi, cursoDesdeArbol } from './cursos.api';

const TREE: CourseTree = {
  schema_version: '1.0.0',
  course_id: 'c1',
  topic: 'SQL',
  title: 'SQL práctico',
  description: '',
  source: 'blueprint',
  certifiable: true,
  completed: false,
  completed_at: null,
  certificate_code: null,
  levels: [
    { id: 'l2', order_index: 2, title: 'JOIN', passing_threshold: 70, state: 'locked', best_score: null },
    { id: 'l1', order_index: 1, title: 'SELECT', passing_threshold: 70, state: 'passed', best_score: 90 },
  ],
};

describe('CursosApi · contrato de learning-paths (Ciclo 1)', () => {
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: ENV_SERVICES, useValue: { levels: 'http://levels.test' } },
      ],
    });
  });

  afterEach(() => TestBed.inject(HttpTestingController).verify());

  it('lee /levels/me (no /certificaciones) y deriva el modelo de vista del estado único por nivel', async () => {
    const pending = TestBed.inject(CursosApi).getCursos();
    TestBed.inject(HttpTestingController).expectOne('http://levels.test/api/v1/levels/me').flush([TREE]);
    const [curso] = await pending;

    expect(curso).toMatchObject({ id: 'c1', nombre: 'SQL práctico', tema: 'SQL', certificable: true, certificado: null, superado: false });
    expect(curso.niveles.map((n) => [n.id, n.estado, n.superado, n.bloqueado])).toEqual([
      ['l1', 'passed', true, false],
      ['l2', 'locked', false, true],
    ]);
    expect(curso.niveles[0].mejorPuntaje).toBe(90);
    expect(curso.preguntasDeRespaldo).toBe(false);
  });

  it('mapea los cursos del catálogo y la revisión del certificado', () => {
    const curso = cursoDesdeArbol({
      ...TREE, source: 'catalog', completed: true, certificate_review: 'rejected', certificate_review_note: 'Repasa la lección 3',
    });
    expect(curso.delCatalogo).toBe(true);
    expect(curso.revision).toBe('rejected');
    expect(curso.notaRevision).toBe('Repasa la lección 3');
    expect(cursoDesdeArbol(TREE).revision).toBeNull();
  });

  it('marca los cursos cuyas preguntas son todas de respaldo', () => {
    expect(cursoDesdeArbol({ ...TREE, question_source: 'template', certifiable: false }).preguntasDeRespaldo).toBe(true);
    expect(cursoDesdeArbol({ ...TREE, question_source: 'mixed' }).preguntasDeRespaldo).toBe(false);
  });
});
