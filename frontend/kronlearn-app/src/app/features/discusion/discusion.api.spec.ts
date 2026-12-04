import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { DiscusionApi } from './discusion.api';

describe('DiscusionApi', () => {
  let api: DiscusionApi;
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
    api = TestBed.inject(DiscusionApi);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('obtiene el debate activo usando /api/v1/forum/current con question_text y author_name', async () => {
    const promise = api.getCurrentQuestion('Ética IA');
    const req = httpMock.expectOne(
      'http://localhost:8006/api/v1/forum/current?topic=%C3%89tica%20IA'
    );
    expect(req.request.method).toBe('GET');
    req.flush({
      id: 'deb-1',
      topic: 'Ética IA',
      question_text: '¿Cómo auditar sesgos?',
      created_at: new Date().toISOString(),
      answers: [
        {
          id: 'ans-1',
          user_ref: 'u-1',
          author_name: 'Ada Lovelace',
          content: 'Con métricas verificables.',
          created_at: new Date().toISOString(),
        },
      ],
    });

    const data = await promise;
    expect(data.question_text).toBe('¿Cómo auditar sesgos?');
    expect(data.answers[0].author_name).toBe('Ada Lovelace');
  });

  it('publica respuesta en /api/v1/forum/current/answer', async () => {
    const promise = api.postAnswer('Mi aporte al debate', 'Ética IA');
    const req = httpMock.expectOne('http://localhost:8006/api/v1/forum/current/answer');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ content: 'Mi aporte al debate', topic: 'Ética IA' });
    req.flush({
      id: 'ans-2',
      user_ref: 'u-2',
      author_name: 'Alan Turing',
      content: 'Mi aporte al debate',
      created_at: new Date().toISOString(),
    });
    const res = await promise;
    expect(res.id).toBe('ans-2');
  });
});
