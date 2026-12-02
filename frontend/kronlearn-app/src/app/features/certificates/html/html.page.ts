import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule, NgForm } from '@angular/forms';
import { BadgeComponent, BentoCardComponent, StateViewComponent } from '../../../design-system';
import { CertificatesApi } from '../certificates.api';
import { CertificateVerifyResponse } from '../models';

@Component({
  standalone: true,
  selector: 'app-cert-html',
  imports: [DatePipe, FormsModule, BadgeComponent, BentoCardComponent, StateViewComponent],
  templateUrl: './html.page.html',
  styleUrls: ['./html.page.css'],
  providers: [CertificatesApi],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CertificateHtmlPage {
  private readonly api = inject(CertificatesApi);

  code = '';
  loading = signal(false);
  error = signal<string | null>(null);
  certificate = signal<CertificateVerifyResponse | null>(null);

  onSubmit(form: NgForm) {
    if (form.invalid) return;
    const trimmedCode = this.code.trim();
    if (!trimmedCode) return;

    this.loading.set(true);
    this.error.set(null);
    this.certificate.set(null);

    this.api.verify(trimmedCode).subscribe({
      next: (res) => {
        this.certificate.set(res);
        this.loading.set(false);
      },
      error: (e) => {
        this.loading.set(false);
        this.error.set(e?.error?.message ?? 'No se pudo obtener el certificado.');
      },
    });
  }

  downloadPdf() {
    const current = this.certificate();
    if (!current) return;

    this.api.download(current.certificate_code).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `diploma-${current.certificate_code}.pdf`;
        link.click();
        URL.revokeObjectURL(url);
      },
      error: () => {
        this.error.set('No se pudo descargar el PDF del certificado.');
      },
    });
  }
}
