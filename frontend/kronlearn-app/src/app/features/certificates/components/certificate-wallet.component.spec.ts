import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { CertificateWalletComponent } from './certificate-wallet.component';

describe('CertificateWalletComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [CertificateWalletComponent],
      providers: [provideRouter([])],
    }).compileComponents();
  });

  it('renderiza certificados emitidos y emite eventos preview/download', () => {
    const fixture = TestBed.createComponent(CertificateWalletComponent);
    fixture.componentRef.setInput('certificates', [
      {
        id: 1,
        student_name: 'Ana',
        course_name: 'Arquitectura IA',
        certificate_code: 'CERT-2026-XYZ',
        issued_at: '2026-12-01T00:00:00Z',
      },
    ]);
    fixture.detectChanges();

    const previews: string[] = [];
    fixture.componentInstance.preview.subscribe((code) => previews.push(code));

    const el = fixture.nativeElement as HTMLElement;
    expect(el.textContent).toContain('Arquitectura IA');
    const previewBtn = el.querySelector('button') as HTMLButtonElement;
    previewBtn.click();
    expect(previews).toEqual(['CERT-2026-XYZ']);
  });
});
