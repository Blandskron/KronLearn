import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { EvaluationApi } from './evaluation.api';

describe('EvaluationApi', () => {
  let api: EvaluationApi;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ENV_SERVICES,
          useValue: { evaluation: 'http://localhost:8006' },
        },
      ],
    });
    api = TestBed.inject(EvaluationApi);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('ya no expone la generación suelta de niveles (la hace learning-paths al materializar)', () => {
    expect('generateLevel' in api).toBe(false);
  });

  it('consulta analytics/competencies y resuelve apelaciones humanas', () => {
    api.getCompetencyAnalytics().subscribe((res) => {
      expect(res.retention_risk).toBe('low');
    });
    const analyticsReq = httpMock.expectOne(
      'http://localhost:8006/api/v1/evaluation/analytics/competencies'
    );
    expect(analyticsReq.request.method).toBe('GET');
    analyticsReq.flush({
      evaluations_count: 2,
      average_score: 85,
      retention_risk: 'low',
      competencies: [],
    });

    api.resolveAppeal('ap-1', { status: 'resolved', resolution_note: 'Revisado' }).subscribe((res) => {
      expect(res.status).toBe('resolved');
    });
    const resolveReq = httpMock.expectOne('http://localhost:8006/api/v1/evaluation/appeals/ap-1');
    expect(resolveReq.request.method).toBe('PATCH');
    resolveReq.flush({
      id: 'ap-1',
      evaluation_id: 'ev-1',
      user_ref: 'u-1',
      reason: 'Motivo',
      status: 'resolved',
      created_at: new Date().toISOString(),
    });
  });
});
