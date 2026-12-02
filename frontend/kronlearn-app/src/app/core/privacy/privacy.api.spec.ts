import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { PrivacyApiService } from './privacy.api';

describe('PrivacyApiService', () => {
  let service: PrivacyApiService;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(PrivacyApiService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('solicita el aviso de privacidad versionado', async () => {
    const promise = service.getNotice();
    const req = httpMock.expectOne((r) => r.url.endsWith('/api/v1/privacy/notice'));
    expect(req.request.method).toBe('GET');
    req.flush({ policy_version: '2026.12.1', controller: 'KronLearn', purposes: [], rights: [] });
    const res = await promise;
    expect(res.policy_version).toBe('2026.12.1');
  });

  it('envía credenciales HttpOnly al exportar datos del perfil', async () => {
    const promise = service.exportProfileData();
    const req = httpMock.expectOne((r) => r.url.endsWith('/api/v1/privacy/export'));
    expect(req.request.withCredentials).toBe(true);
    req.flush({ user_ref: 'u-1', profile: null, consents: [] });
    const res = await promise;
    expect(res['user_ref']).toBe('u-1');
  });
});
