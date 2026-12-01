import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule, NgForm } from '@angular/forms';
import { CertificatesApi } from '../certificates.api';
import { CertificateIssueDto, CertificatePublic } from '../models';

@Component({
  standalone: true,
  selector: 'app-cert-issue',
  imports: [CommonModule, FormsModule],
  templateUrl: './issue.page.html',
  styleUrls: ['./issue.page.css'],
  providers: [CertificatesApi]
})
export class IssueCertificatePage {
  private api = inject(CertificatesApi);

  form: CertificateIssueDto = {
    user_ref: 'me',
    module_id: '',
    student_name: '',
    course_name: ''
  };

  loading = signal(false);
  error = signal<string | null>(null);
  result = signal<CertificatePublic | null>(null);

  onSubmit(f: NgForm) {
    if (f.invalid) return;
    this.loading.set(true);
    this.error.set(null);
    this.result.set(null);

    this.api.issue(this.form).subscribe({
      next: (r) => { this.result.set(r); this.loading.set(false); },
      error: (e) => {
        this.loading.set(false);
        this.error.set(e?.error?.message ?? 'No se pudo emitir el certificado.');
      }
    });
  }
}
