import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule, NgForm } from '@angular/forms';
import { CertificatesApi } from '../certificates.api';
import { CertificateIssueDto, CertificatePublic } from '../models';

@Component({
  standalone: true,
  selector: 'app-cert-issue',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, FormsModule],
  templateUrl: './issue.page.html',
  styleUrls: ['./issue.page.css'],
})
export class IssueCertificatePage {
  private readonly api = inject(CertificatesApi);
  private readonly destroyRef = inject(DestroyRef);

  form: CertificateIssueDto = {
    user_ref: '',
    student_name: '',
    course_name: '',
    discipline: '',
    certificate_type: 'completion',
    evaluation_score: null,
  };

  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly result = signal<CertificatePublic | null>(null);

  onSubmit(f: NgForm): void {
    if (f.invalid) return;
    this.loading.set(true);
    this.error.set(null);
    this.result.set(null);

    const payload: CertificateIssueDto = {
      student_name: this.form.student_name.trim(),
      course_name: this.form.course_name.trim(),
      certificate_type: this.form.certificate_type || 'completion',
    };
    if (this.form.user_ref?.trim()) {
      payload.user_ref = this.form.user_ref.trim();
    }
    if (this.form.discipline?.trim()) {
      payload.discipline = this.form.discipline.trim();
    }
    if (this.form.evaluation_score !== null && this.form.evaluation_score !== undefined) {
      payload.evaluation_score = Number(this.form.evaluation_score);
    }

    this.api
      .issue(payload)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (r) => {
          this.result.set(r);
          this.loading.set(false);
        },
        error: (e: HttpErrorResponse) => {
          this.loading.set(false);
          const detail =
            (typeof e?.error?.detail === 'string' && e.error.detail) ||
            (typeof e?.error?.message === 'string' && e.error.message) ||
            'No se pudo emitir el certificado.';
          this.error.set(detail);
        },
      });
  }
}
