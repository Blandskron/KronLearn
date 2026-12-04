import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { CurriculumApi } from './curriculum.api';

describe('CurriculumApi', () => {
  let api: CurriculumApi;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ENV_SERVICES,
          useValue: {
            curriculum: 'http://localhost:8007',
            training: 'http://localhost:8007',
          },
        },
      ],
    });
    api = TestBed.inject(CurriculumApi);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('envía user_ref y needs_revision en approveLevel', () => {
    api
      .approveLevel('lvl-1', {
        user_ref: 'user-55',
        decision: 'needs_revision',
        reviewer_note: 'Agregar ejemplos',
      })
      .subscribe((res) => {
        expect(res.decision).toBe('needs_revision');
      });

    const req = httpMock.expectOne('http://localhost:8007/api/v1/curriculum/levels/lvl-1/approve');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({
      user_ref: 'user-55',
      decision: 'needs_revision',
      reviewer_note: 'Agregar ejemplos',
    });
    req.flush({
      level_id: 'lvl-1',
      decision: 'needs_revision',
      next_level_triggered: false,
      ai_summary: 'OK',
      suggestions: [],
    });
  });

  it('consulta getMyCourses con paginación y deleteCourse', () => {
    api.getMyCourses(10, 5).subscribe((courses) => {
      expect(courses.length).toBe(0);
    });
    const listReq = httpMock.expectOne(
      'http://localhost:8007/api/v1/curriculum/courses/me?limit=10&offset=5'
    );
    expect(listReq.request.method).toBe('GET');
    listReq.flush([]);

    api.deleteCourse('c-123').subscribe();
    const delReq = httpMock.expectOne('http://localhost:8007/api/v1/curriculum/courses/c-123');
    expect(delReq.request.method).toBe('DELETE');
    delReq.flush(null);
  });
});
