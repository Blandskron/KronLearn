import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { CursosApi, Curso } from '../cursos/cursos.api';
import { ToastService } from '../../shared/services/toast.service';
import { CertificatesApi } from '../certificates/certificates.api';
import { CertificatePublic } from '../certificates/models';
import { CertificateWalletComponent } from '../certificates/components/certificate-wallet.component';
import { firstValueFrom } from 'rxjs';

type CertificacionConEstado = Curso;

@Component({
  standalone: true,
  selector: 'app-mis-certificaciones',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, RouterModule, CertificateWalletComponent],
  templateUrl: './mis-certificaciones.page.html',
  styleUrls: ['./mis-certificaciones.page.css'],
})
export class MisCertificacionesPage implements OnInit {
  private cursosApi = inject(CursosApi);
  private certificatesApi = inject(CertificatesApi);
  private toast = inject(ToastService);
  private router = inject(Router);

  certificaciones = signal<CertificacionConEstado[]>([]);
  issuedCertificates = signal<CertificatePublic[]>([]);
  loading = signal(true);
  stats = signal<{ completed: number; total: number; pct: number }>({
    completed: 0,
    total: 0,
    pct: 0,
  });

  ngOnInit() {
    this.loadCertificaciones();
  }

  private async loadCertificaciones() {
    try {
      this.loading.set(true);
      // Cargar certificaciones y certificados en paralelo
      const [data, userCertificates] = await Promise.all([
        this.cursosApi.getCursos(),
        firstValueFrom(this.certificatesApi.getByUser()).catch(() => [])
      ]);

      // learning-paths ya entrega el estado del curso y su código de certificado: no se adivina por título.
      this.issuedCertificates.set(userCertificates);
      this.certificaciones.set(data);

      const completed = data.filter((c) => c.superado).length;
      const total = data.length;
      const pct = total ? Math.round((completed / total) * 100) : 0;

      this.stats.set({ completed, total, pct });
    } catch {
      this.toast.error('No se pudieron cargar las certificaciones.');
    } finally {
      this.loading.set(false);
    }
  }

  goBack() {
    this.router.navigate(['/dashboard']);
  }

  goToCursoDetalle(certificacionId: string) {
    this.router.navigate(['/cursos', certificacionId, 'workspace']);
  }

  getNivelCompletados(cert: CertificacionConEstado): number {
    return cert.niveles.filter(n => n.superado).length;
  }

  getNivelProgress(cert: CertificacionConEstado): number {
    const total = cert.niveles.length;
    if (!total) return 0;
    const completados = this.getNivelCompletados(cert);
    return Math.round((completados / total) * 100);
  }

  verDiploma(certificacionId: string) {
    const cert = this.certificaciones().find((c) => c.id === certificacionId);
    if (!cert) {
      this.toast.error('No se encontró la certificación.');
      return;
    }
    if (!cert.certificado) {
      this.toast.error(
        cert.revision === 'pending'
          ? 'Tu certificado está en revisión del instructor del curso.'
          : cert.revision === 'rejected'
            ? `El instructor no aprobó tu certificado: ${cert.notaRevision ?? 'revisa tus lecciones'}. Vuelve a rendir una lección para pedir otra revisión.`
            : cert.certificable
          ? 'Tu certificado todavía no está emitido. Completa las 10 lecciones con un promedio de al menos 70 %.'
          : cert.preguntasDeRespaldo
            ? 'Las preguntas de este curso son de respaldo porque no se pudieron generar: es de práctica y no emite certificado.'
            : 'Este es un curso de práctica: no emite certificado.'
      );
      return;
    }
    // El código viaja como state para que no quede en la URL.
    this.router.navigate(['/certificates/preview'], { state: { code: cert.certificado } });
  }

  previewCertificate(code: string) {
    this.router.navigate(['/certificates/preview'], {
      state: { code }
    });
  }

  downloadCertificate(code: string) {
    this.certificatesApi.download(code).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `diploma-${code}.pdf`;
        link.click();
        URL.revokeObjectURL(url);
      },
      error: () => {
        this.toast.error('No se pudo descargar el PDF del certificado.');
      }
    });
  }
}
