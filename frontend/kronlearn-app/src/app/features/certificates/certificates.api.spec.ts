import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { CertificatesApi } from './certificates.api';

describe('CertificatesApi (Ciclo 3)', () => {
  let api: CertificatesApi;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        CertificatesApi,
        { provide: ENV_SERVICES, useValue: { certificates: 'http://localhost:8008' } },
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    });
    api = TestBed.inject(CertificatesApi);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('codifica el código en verify, getIntegrity, getCredential y revoke', () => {
    api.verify('CERT-2026/ABC').subscribe();
    const r1 = httpMock.expectOne('http://localhost:8008/certificates/CERT-2026%2FABC');
    expect(r1.request.method).toBe('GET');
    expect(r1.request.headers.has('Authorization')).toBe(false);
    r1.flush({ id: 1, student_name: 'Ada', course_name: 'IA', certificate_code: 'CERT-2026/ABC', issued_at: '2026-01-01' });

    api.getIntegrity('CERT-2026-1').subscribe();
    const r2 = httpMock.expectOne('http://localhost:8008/certificates/CERT-2026-1/integrity');
    expect(r2.request.method).toBe('GET');
    r2.flush({ certificate_code: 'CERT-2026-1', status: 'valid', snapshot_verified: true, signature_verified: true });

    api.getCredential('CERT-2026-1').subscribe();
    const r3 = httpMock.expectOne('http://localhost:8008/certificates/CERT-2026-1/credential');
    expect(r3.request.method).toBe('GET');
    r3.flush({ type: ['VerifiableCredential'] });

    api.revoke('CERT-2026-1', 'Duplicado histórico').subscribe();
    const r4 = httpMock.expectOne('http://localhost:8008/certificates/CERT-2026-1/revoke');
    expect(r4.request.method).toBe('POST');
    expect(r4.request.body).toEqual({ reason: 'Duplicado histórico' });
    r4.flush({ id: 1, status: 'revoked', valid: false });
  });

  it('envía query params lang y theme en download() y paginación en getByUser()', () => {
    api.download('CERT-1', { lang: 'en', theme: 'dark' }).subscribe();
    const r1 = httpMock.expectOne('http://localhost:8008/certificates/CERT-1/download?lang=en&theme=dark');
    expect(r1.request.responseType).toBe('blob');
    r1.flush(new Blob(['%PDF-1.4'], { type: 'application/pdf' }));

    api.getByUser(20, 10).subscribe();
    const r2 = httpMock.expectOne('http://localhost:8008/certificates/me?limit=20&offset=10');
    expect(r2.request.method).toBe('GET');
    r2.flush([]);
  });
});
