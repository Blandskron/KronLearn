import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { CursosApi, Curso } from '../cursos/cursos.api';
import { ToastService } from '../../shared/services/toast.service';
import { CertificatesApi } from '../certificates/certificates.api';
import { CertificatePublic } from '../certificates/models';
import { CertificateWalletComponent } from '../certificates/components/certificate-wallet.component';
import { firstValueFrom } from 'rxjs';

interface CertificacionConEstado extends Curso {
  superado: boolean;
  bloqueado: boolean;
}

@Component({
  standalone: true,
  selector: 'app-mis-certificaciones',
  imports: [CommonModule, RouterModule, CertificateWalletComponent],
  templateUrl: './mis-certificaciones.page.html',
  styleUrls: ['./mis-certificaciones.page.css'],
  providers: [CursosApi],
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

  // Mapeo de nombre de certificación a código de certificado
  private certificateCodes = new Map<string, string>();

  ngOnInit() {
    this.loadCertificaciones();
  }

  private async loadCertificaciones() {
    try {
      this.loading.set(true);
      const segmento = localStorage.getItem('perfil_segmento')?.toLowerCase() || 'alfa';

      // Cargar certificaciones y certificados en paralelo
      const [data, userCertificates] = await Promise.all([
        this.cursosApi.getCursos(segmento),
        firstValueFrom(this.certificatesApi.getByUser()).catch(() => [])
      ]);

      // Mapear códigos de certificados por nombre de curso y almacenar en billetera
      this.issuedCertificates.set(userCertificates);
      this.certificateCodes.clear();
      userCertificates.forEach(cert => {
        this.certificateCodes.set(cert.course_name, cert.certificate_code);
        this.certificateCodes.set(cert.course_name.trim().toLowerCase(), cert.certificate_code);
      });

      const certificacionesProcesadas = data.map((c) => {
        const superado = c.niveles.length >= 10 && c.niveles.every((n) => n.superado);
        return { ...c, superado, bloqueado: false };
      });

      this.certificaciones.set(certificacionesProcesadas);

      const completed = certificacionesProcesadas.filter((c) => c.superado).length;
      const total = certificacionesProcesadas.length;
      const pct = total ? Math.round((completed / total) * 100) : 0;

      this.stats.set({ completed, total, pct });
    } catch (err) {
      console.error('❌ Error al cargar certificaciones:', err);
      this.toast.error('No se pudieron cargar las certificaciones.');
    } finally {
      this.loading.set(false);
    }
  }

  goBack() {
    this.router.navigate(['/dashboard']);
  }

  goToCursoDetalle(certificacionId: string | number) {
    this.router.navigate(['/cursos', certificacionId, 'niveles']);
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

  verDiploma(certificacionId: string | number) {
    // Buscar la certificación por ID para obtener su nombre
    const cert = this.certificaciones().find(c => String(c.id) === String(certificacionId));
    if (!cert) {
      this.toast.error('No se encontró la certificación.');
      return;
    }

    const segmentoCapitalizado = cert.segmento.charAt(0).toUpperCase() + cert.segmento.slice(1).toLowerCase();
    const courseNameWithSegment = `${cert.nombre} - ${segmentoCapitalizado}`;

    // Buscar el código por título exacto del curso o con sufijo de segmento (case-insensitive)
    const certificateCode =
      this.certificateCodes.get(cert.nombre) ||
      this.certificateCodes.get(cert.nombre.trim().toLowerCase()) ||
      this.certificateCodes.get(courseNameWithSegment) ||
      this.certificateCodes.get(courseNameWithSegment.trim().toLowerCase());

    if (!certificateCode) {
      this.toast.error(
        'Aún no tienes certificado emitido para este curso. Completa las 10 lecciones (10 preguntas c/u) y obtén aprobación de rúbrica.'
      );
      return;
    }

    // Navegar a la página de vista previa con el código del certificado
    // Pasamos el código como state para que no sea visible en la URL
    this.router.navigate(['/certificates/preview'], {
      state: { code: certificateCode }
    });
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
