import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import {
  BadgeComponent,
  BentoCardComponent,
  ProgressTrackerComponent,
  StateViewComponent,
} from '../../../design-system';
import { Competencia, EntrenamientoApi, Palabra } from '../entrenamiento.api';

@Component({
  standalone: true,
  selector: 'entrenamiento-detail-page',
  templateUrl: './detail.page.html',
  styleUrls: ['./detail.page.css'],
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, BentoCardComponent, BadgeComponent, ProgressTrackerComponent, StateViewComponent],
})
export class DetailPage implements OnInit {
  private readonly api = inject(EntrenamientoApi);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);

  readonly competencia = signal('');
  readonly palabras = signal<Palabra[]>([]);
  readonly indice = signal(0);
  readonly mostrandoSignificado = signal(false);
  readonly cargando = signal(true);
  readonly errorMsg = signal('');

  readonly actual = computed<Palabra | null>(() => this.palabras()[this.indice()] ?? null);

  ngOnInit(): void {
    const comp = this.route.snapshot.paramMap.get('competencia');
    if (!comp) {
      void this.router.navigate(['/entrenamiento/list']);
      return;
    }
    this.competencia.set(comp);
    void this.cargarPalabras(comp);
  }

  async cargarPalabras(competencia: string): Promise<void> {
    this.cargando.set(true);
    this.errorMsg.set('');
    try {
      const data: Competencia = await this.api.getPalabrasPorCompetencia(competencia);
      this.palabras.set(data.palabras ?? []);
      this.indice.set(0);
      this.mostrandoSignificado.set(false);
    } catch {
      this.errorMsg.set('No pudimos cargar los términos de esta competencia.');
    } finally {
      this.cargando.set(false);
    }
  }

  toggleTarjeta(): void {
    this.mostrandoSignificado.update((v) => !v);
  }

  anterior(): void {
    if (this.indice() > 0) {
      this.indice.update((i) => i - 1);
      this.mostrandoSignificado.set(false);
    }
  }

  siguiente(): void {
    if (this.indice() < this.palabras().length - 1) {
      this.indice.update((i) => i + 1);
      this.mostrandoSignificado.set(false);
    } else {
      void this.router.navigate(['/entrenamiento/list']);
    }
  }
}
