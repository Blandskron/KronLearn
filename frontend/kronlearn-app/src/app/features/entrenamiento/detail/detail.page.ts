import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { EntrenamientoApi, Palabra, Competencia } from '../entremaniento.api';

@Component({
  standalone: true,
  selector: 'entrenamiento-detail-page',
  templateUrl: './detail.page.html',
  styleUrls: ['./detail.page.css'],
  imports: [CommonModule],
})
export class DetailPage implements OnInit {
  private api = inject(EntrenamientoApi);
  private route = inject(ActivatedRoute);
  private router = inject(Router);

  competencia = signal<string>('');
  palabras = signal<Palabra[]>([]);
  indice = signal<number>(0);
  mostrandoSignificado = signal<boolean>(false);
  cargando = signal<boolean>(true);

  async ngOnInit() {
    const competencia = this.route.snapshot.paramMap.get('competencia');
    if (!competencia) {
      this.router.navigate(['/entrenamiento/list']);
      return;
    }

    this.competencia.set(competencia);
    await this.cargarPalabras(competencia);
  }

  private async cargarPalabras(competencia: string) {
    try {
      this.cargando.set(true);
      const data: Competencia = await this.api.getPalabrasPorCompetencia(competencia);
      this.palabras.set(data.palabras);
    } catch (err) {
      console.error('❌ Error al cargar palabras:', err);
    } finally {
      this.cargando.set(false);
    }
  }

  toggleTarjeta() {
    this.mostrandoSignificado.update((v) => !v);
  }

  siguiente() {
    if (this.indice() < this.palabras().length - 1) {
      this.indice.update((i) => i + 1);
      this.mostrandoSignificado.set(false);
    } else {
      this.router.navigate(['/entrenamiento/list']);
    }
  }
}
