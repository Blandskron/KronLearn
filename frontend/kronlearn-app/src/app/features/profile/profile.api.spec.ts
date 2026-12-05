import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ProfileApi, profileErrorCode } from './profile.api';

describe('ProfileApi', () => {
  let http: HttpTestingController;
  let api: ProfileApi;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    api = TestBed.inject(ProfileApi);
  });

  afterEach(() => http.verify());

  it('init no envía user_ref y marca el reinicio en la query', () => {
    const payload = { age: 30, target_topic: 'SQL', prior_knowledge_level: 'beginner', pace: 'moderate', language: 'es' } as const;
    api.init(payload, true).subscribe();
    const req = http.expectOne((r) => r.url.endsWith('/api/v1/profile/init?restart=true'));
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(payload);
    expect(req.request.headers.has('Authorization')).toBe(false); // lo agrega el interceptor
    req.flush({});
  });

  it('las respuestas y la rectificación usan las rutas del contrato', () => {
    api.submitAnswers([{ scenario_id: 's1', selected_option: 'B' }]).subscribe();
    const answers = http.expectOne((r) => r.url.endsWith('/api/v1/profile/answers'));
    expect(answers.request.body).toEqual({ answers: [{ scenario_id: 's1', selected_option: 'B' }] });
    answers.flush({});

    api.update({ pace: 'intensive' }).subscribe();
    const patch = http.expectOne((r) => r.url.endsWith('/api/v1/profile/me'));
    expect(patch.request.method).toBe('PATCH');
    patch.flush({});

    api.diagnostic().subscribe();
    http.expectOne((r) => r.url.endsWith('/api/v1/profile/me/diagnostic')).flush({ status: 'draft', scenarios: [] });
  });

  it('profileErrorCode traduce errores del servicio', () => {
    const withCode = new HttpErrorResponse({ status: 409, error: { detail: { code: 'profile_exists' } } });
    expect(profileErrorCode(withCode)).toBe('profile_exists');
    expect(profileErrorCode(new HttpErrorResponse({ status: 429 }))).toBe('rate_limited');
    expect(profileErrorCode(new HttpErrorResponse({ status: 503 }))).toBe('unavailable');
    expect(profileErrorCode(new Error('x'))).toBeNull();
  });
});
