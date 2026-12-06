import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { BadgeComponent, ProgressTrackerComponent, StateViewComponent } from '../../../design-system';
import { CursosApi, Curso } from '../cursos.api';

/**
 * Mis cursos (auditoría learning-paths, Ciclo 4): cada curso es un enlace real al workspace, con su avance y
 * su condición (certificable o de práctica) tal como la envía learning-paths. Nada se recalcula aquí.
 */
@Component({
  standalone: true,
  selector: 'cursos-list-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './list.page.html',
  styleUrls: ['./list.page.css'],
  imports: [RouterLink, BadgeComponent, ProgressTrackerComponent, StateViewComponent],
})
export class ListPage implements OnInit {
  private readonly api = inject(CursosApi);

  readonly cursos = signal<Curso[]>([]);
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set(null);
    try {
      this.cursos.set(await this.api.getCursos());
    } catch {
      this.error.set('No pudimos cargar tus cursos. Revisa tu conexión e inténtalo de nuevo.');
    } finally {
      this.loading.set(false);
    }
  }

  aprobadas(c: Curso): number {
    return c.niveles.filter((n) => n.superado).length;
  }

  /** Lección por la que sigue el estudiante (la primera pendiente que puede evaluar). */
  siguiente(c: Curso): string | null {
    const n = c.niveles.find((lvl) => !lvl.superado && !lvl.bloqueado);
    return n ? `Lección ${n.orden}: ${n.nombre}` : null;
  }
}
