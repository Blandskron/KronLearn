import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule, NgForm } from '@angular/forms';
import { CertificatesApi } from '../certificates.api';
import { CertificateVerifyResponse } from '../models';

@Component({
  standalone: true,
  selector: 'app-cert-verify',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, FormsModule],
  templateUrl: './verify.page.html',
  styleUrls: ['./verify.page.css'],
  providers: [CertificatesApi]
})
export class VerifyCertificatePage {
  private api = inject(CertificatesApi);

  code = '';
  loading = signal(false);
  error = signal<string | null>(null);
  result = signal<CertificateVerifyResponse | null>(null);

  onSubmit(form: NgForm) {
    if (form.invalid) return;
    this.loading.set(true);
    this.error.set(null);
    this.result.set(null);

    this.api.verify(this.code).subscribe({
      next: (r) => { this.result.set(r); this.loading.set(false); },
      error: (e) => {
        this.loading.set(false);
        this.error.set(e?.error?.message ?? 'No se pudo verificar el certificado.');
      }
    });
  }
}
