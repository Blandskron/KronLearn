import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { EntrenamientoApi, Competencia } from '../entremaniento.api';

@Component({
  standalone: true,
  selector: 'entrenamiento-list-page',
  templateUrl: './list.page.html',
  styleUrls: ['./list.page.css'],
  imports: [CommonModule],
})
export class ListPage implements OnInit {
  private api = inject(EntrenamientoApi);
  private router = inject(Router);

  competencias = signal<Competencia[]>([]);
  cargando = signal<boolean>(true);

  async ngOnInit() {
    console.log('🔄 Iniciando carga de competencias...');
    try {
      const data = await this.api.getCompetencias();
      console.log('✅ Competencias recibidas:', data);
      console.log('📊 Total de competencias:', data.length);
      this.competencias.set(data);
    } catch (err) {
      console.error('❌ Error al cargar competencias', err);
      console.error('❌ Detalles del error:', JSON.stringify(err, null, 2));
    } finally {
      this.cargando.set(false);
      console.log('🏁 Carga finalizada. Competencias en estado:', this.competencias().length);
    }
  }

  openCompetencia(competencia: string) {
    this.router.navigate(['/entrenamiento', competencia]);
  }
}
