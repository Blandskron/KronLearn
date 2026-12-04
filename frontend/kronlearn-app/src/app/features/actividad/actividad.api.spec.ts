import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { ActividadApi } from './actividad.api';

describe('ActividadApi', () => {
  let api: ActividadApi;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ENV_SERVICES,
          useValue: {
            training: 'http://localhost:8007',
          },
        },
      ],
    });
    api = TestBed.inject(ActividadApi);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('consulta getRandom con filtro de temática', async () => {
    const promise = api.getRandom('UX');
    const req = httpMock.expectOne('http://localhost:8007/api/v1/training/random?topic=UX');
    expect(req.request.method).toBe('GET');
    req.flush({
      id: 'qt-1',
      topic: 'UX',
      title: 'Contraste',
      question: '¿Ratio AA?',
      option_a: '2:1',
      option_b: '4.5:1',
      option_c: '1:1',
      option_d: '10:1',
    });
    const res = await promise;
    expect(res.id).toBe('qt-1');
  });

  it('normaliza selected_option a mayúsculas en checkAnswer', async () => {
    const promise = api.checkAnswer('qt-1', 'b');
    const req = httpMock.expectOne('http://localhost:8007/api/v1/training/qt-1/answer');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ selected_option: 'B' });
    req.flush({ training_id: 'qt-1', correct: true, correct_option: 'B' });
    const res = await promise;
    expect(res.correct).toBe(true);
  });
});
