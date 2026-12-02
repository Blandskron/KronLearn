import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { CommonModule } from '@angular/common';
import { CursosApi, Curso } from '../cursos.api';

@Component({
  standalone: true,
  selector: 'niveles-page',
  templateUrl: './niveles.page.html',
  styleUrls: ['./niveles.page.css'],
  imports: [CommonModule],
})
export class NivelesPage implements OnInit {
  private api = inject(CursosApi);
  private route = inject(ActivatedRoute);
  private router = inject(Router);

  curso = signal<Curso | null>(null);

  async ngOnInit() {
    const id = this.route.snapshot.paramMap.get('id');
    const perfilSegmento =
      (typeof window !== 'undefined' ? localStorage.getItem('perfil_segmento')?.toLowerCase() : null) || 'alfa';

    const cursos = await this.api.getCursos(perfilSegmento);
    this.curso.set(cursos.find((c) => String(c.id) === String(id)) || null);
  }

  openPreguntas(nivelId: string | number) {
    this.router.navigate(['/cursos/niveles', nivelId, 'preguntas']);
  }
}
