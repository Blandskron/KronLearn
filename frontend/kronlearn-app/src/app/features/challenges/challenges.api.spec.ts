import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { ChallengesApi } from './challenges.api';

describe('ChallengesApi', () => {
  let api: ChallengesApi;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ENV_SERVICES,
          useValue: { challenges: 'http://localhost:8030' },
        },
      ],
    });
    api = TestBed.inject(ChallengesApi);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('requests /api/v1/challenges/me with query filters', () => {
    api.mine({ limit: 10, offset: 5, status: 'accepted', role: 'received' }).subscribe((rows) => {
      expect(rows).toEqual([]);
    });

    const req = httpMock.expectOne(
      'http://localhost:8030/api/v1/challenges/me?limit=10&offset=5&status=accepted&role=received'
    );
    expect(req.request.method).toBe('GET');
    req.flush([]);
  });

  it('sends canonical ChallengeSendIn payload to /send', () => {
    api
      .send({
        challenged_ref: 'u2',
        topic: 'Python Avanzado',
        course_id: 'c-1',
        message: '¿Aceptas?',
      })
      .subscribe((res) => {
        expect(res.id).toBe('ch-1');
      });

    const req = httpMock.expectOne('http://localhost:8030/api/v1/challenges/send');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({
      challenged_ref: 'u2',
      topic: 'Python Avanzado',
      course_id: 'c-1',
      message: '¿Aceptas?',
    });
    req.flush({
      id: 'ch-1',
      challenger_ref: 'u1',
      challenged_ref: 'u2',
      topic: 'Python Avanzado',
      status: 'sent',
      created_at: '2026-12-03T12:00:00Z',
      updated_at: '2026-12-03T12:00:00Z',
    });
  });

  it('URL-encodes challenge id on updateStatus and submitScore', () => {
    api.updateStatus('ch/123', 'accepted').subscribe();
    const patchReq = httpMock.expectOne(
      'http://localhost:8030/api/v1/challenges/ch%2F123/status'
    );
    expect(patchReq.request.method).toBe('PATCH');
    expect(patchReq.request.body).toEqual({ status: 'accepted' });
    patchReq.flush({});

    api.submitScore('ch/123', { correct_answers: 4, total_questions: 5 }).subscribe();
    const scoreReq = httpMock.expectOne(
      'http://localhost:8030/api/v1/challenges/ch%2F123/submit-score'
    );
    expect(scoreReq.request.method).toBe('POST');
    expect(scoreReq.request.body).toEqual({ correct_answers: 4, total_questions: 5 });
    scoreReq.flush({
      challenge_id: 'ch/123',
      status: 'accepted',
      scores: { 'anon:1': 80 },
      winner_handle: null,
      is_tie: false,
    });
  });

  it('fetches weekly league with limit query param', () => {
    api.weeklyLeague(15).subscribe((entries) => {
      expect(entries.length).toBe(1);
    });
    const req = httpMock.expectOne(
      'http://localhost:8030/api/v1/challenges/leagues/weekly?limit=15'
    );
    expect(req.request.method).toBe('GET');
    req.flush([{ rank: 1, handle: 'anon:abc', wins: 2, points: 180 }]);
  });
});
