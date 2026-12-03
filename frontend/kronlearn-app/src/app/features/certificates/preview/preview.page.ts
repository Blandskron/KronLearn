import { isPlatformBrowser } from '@angular/common';
import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, PLATFORM_ID, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';
import { ActivatedRoute, Router } from '@angular/router';
import { CertificatesApi } from '../certificates.api';

@Component({
  standalone: true,
  selector: 'app-certificate-preview',
  imports: [],
  templateUrl: './preview.page.html',
  styleUrls: ['./preview.page.css'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CertificatePreviewPage implements OnInit {
  private readonly api = inject(CertificatesApi);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly sanitizer = inject(DomSanitizer);
  private readonly destroyRef = inject(DestroyRef);
  private readonly platformId = inject(PLATFORM_ID);

  readonly certificateUrl = signal<SafeResourceUrl | null>(null);
  readonly certificateCode = signal('');
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);
  readonly downloading = signal(false);

  private activeObjectUrl: string | null = null;

  constructor() {
    this.destroyRef.onDestroy(() => {
      if (this.activeObjectUrl && isPlatformBrowser(this.platformId)) {
        URL.revokeObjectURL(this.activeObjectUrl);
        this.activeObjectUrl = null;
      }
    });
  }

  ngOnInit(): void {
    const historyState = isPlatformBrowser(this.platformId) ? window.history.state : null;
    const code = (historyState?.code || this.route.snapshot.queryParamMap.get('code') || '').trim();
    this.certificateCode.set(code);

    if (!code) {
      this.error.set('No se proporcionó un código de certificado válido.');
      this.loading.set(false);
      return;
    }

    this.loadCertificate();
  }

  loadCertificate(): void {
    const code = this.certificateCode();
    if (!code) return;

    this.loading.set(true);
    this.error.set(null);

    this.api
      .download(code)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (blob) => {
          if (!blob || blob.type !== 'application/pdf') {
            this.error.set('El archivo recibido no es un documento PDF válido.');
            this.loading.set(false);
            return;
          }
          if (isPlatformBrowser(this.platformId)) {
            if (this.activeObjectUrl) {
              URL.revokeObjectURL(this.activeObjectUrl);
            }
            const url = URL.createObjectURL(blob);
            this.activeObjectUrl = url;
            this.certificateUrl.set(this.sanitizer.bypassSecurityTrustResourceUrl(url));
          }
          this.loading.set(false);
        },
        error: () => {
          this.error.set('No se pudo cargar el certificado. Verifica que el código sea válido.');
          this.loading.set(false);
        },
      });
  }

  downloadPdf(): void {
    const code = this.certificateCode();
    if (!code || !isPlatformBrowser(this.platformId)) return;

    this.downloading.set(true);
    this.api
      .download(code)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (blob) => {
          const url = window.URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `diploma-${code}.pdf`;
          a.click();
          URL.revokeObjectURL(url);
          this.downloading.set(false);
        },
        error: () => {
          this.error.set('No se pudo descargar el PDF del certificado.');
          this.downloading.set(false);
        },
      });
  }

  goBack(): void {
    void this.router.navigate(['/mis-certificaciones']);
  }
}
