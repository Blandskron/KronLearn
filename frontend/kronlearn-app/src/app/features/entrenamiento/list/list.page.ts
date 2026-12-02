import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { BadgeComponent, StateViewComponent } from '../../../design-system';
import { Competencia, EntrenamientoApi } from '../entrenamiento.api';

@Component({
  standalone: true,
  selector: 'entrenamiento-list-page',
  templateUrl: './list.page.html',
  styleUrls: ['./list.page.css'],
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, RouterLink, BadgeComponent, StateViewComponent],
})
export class ListPage implements OnInit {
  private readonly api = inject(EntrenamientoApi);
  private readonly router = inject(Router);

  readonly competencias = signal<Competencia[]>([]);
  readonly cargando = signal(true);
  readonly errorMsg = signal('');
  readonly searchQuery = signal('');

  readonly filteredCompetencias = computed(() => {
    const q = this.searchQuery().trim().toLowerCase();
    if (!q) return this.competencias();
    return this.competencias().filter(
      (c) =>
        c.competencia.toLowerCase().includes(q) ||
        c.palabras.some(
          (p) =>
            p.palabra.toLowerCase().includes(q) ||
            p.significado.toLowerCase().includes(q)
        )
    );
  });

  readonly totalTerms = computed(() =>
    this.competencias().reduce((sum, c) => sum + c.palabras.length, 0)
  );

  ngOnInit(): void {
    void this.loadCompetencias();
  }

  async loadCompetencias(): Promise<void> {
    this.cargando.set(true);
    this.errorMsg.set('');
    try {
      const data = await this.api.getCompetencias();
      this.competencias.set(data);
    } catch {
      this.errorMsg.set('No pudimos cargar el glosario de competencias.');
    } finally {
      this.cargando.set(false);
    }
  }

  openCompetencia(competencia: string): void {
    void this.router.navigate(['/entrenamiento', competencia]);
  }
}
