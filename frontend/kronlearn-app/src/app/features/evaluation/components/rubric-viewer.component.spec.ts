import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ENV_SERVICES } from '../../../core/config/environment.token';
import { RubricViewerComponent } from './rubric-viewer.component';

describe('RubricViewerComponent', () => {
  let httpMock: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [RubricViewerComponent],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ENV_SERVICES,
          useValue: {
            auth: 'http://localhost:8000',
            profile: 'http://localhost:8001',
            curriculum: 'http://localhost:8007',
            evaluation: 'http://localhost:8006',
            certificates: 'http://localhost:8008',
            gamification: 'http://localhost:8002',
            notifications: 'http://localhost:8005',
          },
        },
      ],
    }).compileComponents();
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('muestra criterios ponderados y envía apelación humana (GDPR Art. 22)', async () => {
    const fixture = TestBed.createComponent(RubricViewerComponent);
    fixture.componentRef.setInput('evaluationId', 'eval-101');
    fixture.componentRef.setInput('objectiveMet', false);
    fixture.componentRef.setInput('overallScore', 62);
    fixture.componentRef.setInput('criteria', [
      { name: 'Claridad', description: 'Explica con precisión.', weight: 1.0, score: 62 },
    ]);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    expect(el.textContent).toContain('Claridad');
    expect(el.textContent).toContain('Peso 100%');

    fixture.componentInstance.appealReason = 'Solicito revisión por un tutor humano.';
    const appealPromise = fixture.componentInstance.submitAppeal();

    const req = httpMock.expectOne('http://localhost:8006/api/v1/evaluation/appeal');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({
      evaluation_id: 'eval-101',
      reason: 'Solicito revisión por un tutor humano.',
    });
    req.flush({ status: 'submitted', evaluation_id: 'eval-101' });

    await appealPromise;
    expect(fixture.componentInstance.appealStatus()).toContain('Solicitud enviada a revisión humana.');
  });
});
