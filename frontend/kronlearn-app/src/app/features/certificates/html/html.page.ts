import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule, NgForm } from '@angular/forms';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { CertificatesApi } from '../certificates.api';

@Component({
  standalone: true,
  selector: 'app-cert-html',
  imports: [CommonModule, FormsModule],
  templateUrl: './html.page.html',
  styleUrls: ['./html.page.css'],
  providers: [CertificatesApi]
})
export class CertificateHtmlPage {
  private api = inject(CertificatesApi);
  private sanitizer = inject(DomSanitizer);

  code = '';
  loading = signal(false);
  error = signal<string | null>(null);
  safeHtml: SafeHtml | null = null;

  onSubmit(form: NgForm) {
    if (form.invalid) return;
    this.loading.set(true);
    this.error.set(null);
    this.safeHtml = null;

    this.api.html(this.code).subscribe({
      next: (rawHtml) => {
        // El HTML proviene de nuestro microservicio (confiable).
        // Si quieres extremar seguridad, podrías limpiar el HTML en backend.
        this.safeHtml = this.sanitizer.bypassSecurityTrustHtml(rawHtml);
        this.loading.set(false);
      },
      error: (e) => {
        this.loading.set(false);
        this.error.set(e?.error?.message ?? 'No se pudo obtener el HTML.');
      }
    });
  }
}
