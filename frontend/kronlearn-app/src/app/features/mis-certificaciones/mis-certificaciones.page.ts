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
      userCertificates.forEach(cert => {
        this.certificateCodes.set(cert.course_name, cert.certificate_code);
      });

      const certificacionesProcesadas = data.map((c, i, arr) => {
        const superado = c.niveles.every((n) => n.superado);
        const bloqueado = i === 0 ? false : !arr[i - 1].niveles.every((n) => n.superado);
        return { ...c, superado, bloqueado };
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

  goToCursoDetalle(certificacionId: number) {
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

  verDiploma(certificacionId: number) {
    // Buscar la certificación por ID para obtener su nombre
    const cert = this.certificaciones().find(c => c.id === certificacionId);
    if (!cert) {
      this.toast.error('No se encontró la certificación.');
      return;
    }

    // Construir el nombre del curso con el formato: "Nombre - Segmento"
    // Capitalizar la primera letra del segmento
    const segmentoCapitalizado = cert.segmento.charAt(0).toUpperCase() + cert.segmento.slice(1).toLowerCase();
    const courseName = `${cert.nombre} - ${segmentoCapitalizado}`;

    // Buscar el código del certificado usando el nombre completo del curso
    const certificateCode = this.certificateCodes.get(courseName);
    if (!certificateCode) {
      this.toast.error('No se encontró el código del certificado.');
      console.error(`No se encontró certificado para: ${courseName}`);
      console.error('Certificados disponibles:', Array.from(this.certificateCodes.keys()));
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
