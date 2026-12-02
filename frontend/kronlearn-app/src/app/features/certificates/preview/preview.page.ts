import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, inject, signal, ElementRef, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';
import { CertificatesApi } from '../certificates.api';

@Component({
  standalone: true,
  selector: 'app-certificate-preview',
  imports: [CommonModule],
  templateUrl: './preview.page.html',
  styleUrls: ['./preview.page.css'],
  providers: [CertificatesApi],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CertificatePreviewPage implements OnInit {
  private api = inject(CertificatesApi);
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private sanitizer = inject(DomSanitizer);
  private destroyRef = inject(DestroyRef);

  @ViewChild('certificateFrame', { static: false }) certificateFrame?: ElementRef<HTMLIFrameElement>;

  certificateUrl = signal<SafeResourceUrl | null>(null);
  loading = signal(true);
  error = signal<string | null>(null);
  downloading = signal(false);

  private certificateCode = '';
  private activeObjectUrl: string | null = null;

  constructor() {
    this.destroyRef.onDestroy(() => {
      if (this.activeObjectUrl) {
        URL.revokeObjectURL(this.activeObjectUrl);
        this.activeObjectUrl = null;
      }
    });
  }

  ngOnInit() {
    const historyState = window.history.state;
    this.certificateCode = historyState?.code ||
                           this.route.snapshot.queryParamMap.get('code') || '';

    if (!this.certificateCode) {
      this.error.set('No se proporcionó un código de certificado válido.');
      this.loading.set(false);
      return;
    }

    this.loadCertificate();
  }

  private loadCertificate() {
    this.loading.set(true);
    this.error.set(null);

    this.api.download(this.certificateCode).subscribe({
      next: (blob) => {
        if (!blob || blob.type !== 'application/pdf') {
          this.error.set('El archivo recibido no es un documento PDF válido.');
          this.loading.set(false);
          return;
        }
        if (this.activeObjectUrl) {
          URL.revokeObjectURL(this.activeObjectUrl);
        }
        const url = URL.createObjectURL(blob);
        this.activeObjectUrl = url;
        this.certificateUrl.set(this.sanitizer.bypassSecurityTrustResourceUrl(url));
        this.loading.set(false);
      },
      error: () => {
        this.error.set('No se pudo cargar el certificado. Verifica que el código sea válido.');
        this.loading.set(false);
      }
    });
  }

  downloadPdf() {
    if (!this.certificateCode) return;

    this.downloading.set(true);
    this.api.download(this.certificateCode).subscribe({
      next: (blob) => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `diploma-${this.certificateCode}.pdf`;
        a.click();
        URL.revokeObjectURL(url);
        this.downloading.set(false);
      },
      error: (err) => {
        console.error('Error al descargar PDF:', err);
        this.error.set('No se pudo descargar el PDF del certificado.');
        this.downloading.set(false);
      }
    });
  }

  goBack() {
    this.router.navigate(['/mis-certificaciones']);
  }
}
