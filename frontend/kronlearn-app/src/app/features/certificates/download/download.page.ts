import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule, NgForm } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { CertificatesApi } from '../certificates.api';

@Component({
  standalone: true,
  selector: 'app-cert-download',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, FormsModule],
  templateUrl: './download.page.html',
  styleUrls: ['./download.page.css'],
  providers: [CertificatesApi]
})
export class CertificateDownloadPage implements OnInit {
  private api = inject(CertificatesApi);
  private route = inject(ActivatedRoute);

  code = '';
  loading = signal(false);
  error = signal<string | null>(null);

  ngOnInit() {
    // Auto-populate code from query params if present
    const codeParam = this.route.snapshot.queryParamMap.get('code');
    if (codeParam) {
      this.code = codeParam;
    }
  }

  onSubmit(form: NgForm) {
    if (form.invalid) return;
    this.loading.set(true);
    this.error.set(null);

    this.api.download(this.code).subscribe({
      next: (blob) => {
        this.loading.set(false);
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url; a.download = `certificate-${this.code}.pdf`; a.click();
        URL.revokeObjectURL(url);
      },
      error: (e) => {
        this.loading.set(false);
        this.error.set(e?.error?.message ?? 'No se pudo descargar el PDF.');
      }
    });
  }
}
