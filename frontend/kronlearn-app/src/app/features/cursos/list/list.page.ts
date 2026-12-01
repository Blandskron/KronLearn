import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { CursosApi, Curso } from '../cursos.api';

@Component({
  standalone: true,
  selector: 'cursos-list-page',
  templateUrl: './list.page.html',
  styleUrls: ['./list.page.css'],
  imports: [CommonModule],
})
export class ListPage implements OnInit {
  private api = inject(CursosApi);
  private router = inject(Router);

  cursos = signal<Curso[]>([]);
  loading = signal<boolean>(true);

  async ngOnInit() {
    try {
      const perfilSegmento =
        localStorage.getItem('perfil_segmento')?.toLowerCase() || 'alfa';

      const data = await this.api.getCursos(perfilSegmento);

      // ✅ procesar estados superado/bloqueado
      const cursosProcesados = data.map((c, i) => {
        const completado = c.niveles.every((n) => n.superado);
        const bloqueado = i === 0 ? false : !data[i - 1].niveles.every((n) => n.superado);
        return { ...c, superado: completado, bloqueado };
      });

      this.cursos.set(cursosProcesados);
    } catch (err) {
      console.error('Error al cargar cursos', err);
    } finally {
      this.loading.set(false);
    }
  }

  openNiveles(curso: Curso) {
    if (curso.bloqueado) return; // 🚫 bloqueado
    this.router.navigate(['/cursos', curso.id, 'niveles']);
  }
}
