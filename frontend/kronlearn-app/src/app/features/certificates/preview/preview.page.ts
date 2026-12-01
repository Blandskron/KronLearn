import { Component, OnInit, inject, signal, ElementRef, ViewChild } from '@angular/core';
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
  providers: [CertificatesApi]
})
export class CertificatePreviewPage implements OnInit {
  private api = inject(CertificatesApi);
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private sanitizer = inject(DomSanitizer);

  @ViewChild('certificateFrame', { static: false }) certificateFrame?: ElementRef<HTMLIFrameElement>;

  certificateUrl = signal<SafeResourceUrl | null>(null);
  loading = signal(true);
  error = signal<string | null>(null);
  downloading = signal(false);

  private certificateCode = '';
  private certificateHtmlContent = '';

  ngOnInit() {
    // Obtener el código del certificado desde el estado de navegación o query params
    // Intentar desde window.history.state primero (funciona después de la navegación)
    const historyState = window.history.state;
    this.certificateCode = historyState?.code ||
                           this.route.snapshot.queryParamMap.get('code') || '';

    console.log('Certificate code from state:', this.certificateCode);
    console.log('History state:', historyState);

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

    // Cargar el PDF directamente para mostrarlo en el iframe
    this.api.download(this.certificateCode).subscribe({
      next: (blob) => {
        // Crear una URL del blob PDF para mostrarlo en el iframe
        const url = URL.createObjectURL(blob);
        this.certificateUrl.set(this.sanitizer.bypassSecurityTrustResourceUrl(url));
        this.loading.set(false);
      },
      error: (err) => {
        console.error('Error al cargar certificado:', err);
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
