import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { BadgeComponent, BentoCardComponent, StateViewComponent } from '../../../design-system';
import { ActividadApi, Training } from '../actividad.api';

@Component({
  standalone: true,
  selector: 'actividad-list-page',
  templateUrl: './list.page.html',
  styleUrls: ['./list.page.css'],
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, BentoCardComponent, BadgeComponent, StateViewComponent],
})
export class ActividadListPage implements OnInit {
  private readonly api = inject(ActividadApi);
  private readonly router = inject(Router);

  readonly trainings = signal<Training[]>([]);
  readonly loading = signal(true);
  readonly errorMsg = signal('');

  readonly topics = computed(() => {
    const set = new Set<string>();
    for (const t of this.trainings()) {
      if (t.topic?.trim()) set.add(t.topic.trim());
    }
    return Array.from(set);
  });

  ngOnInit(): void {
    void this.loadTrainings();
  }

  async loadTrainings(): Promise<void> {
    this.loading.set(true);
    this.errorMsg.set('');
    try {
      const data = await this.api.getAll();
      this.trainings.set(data);
    } catch {
      this.errorMsg.set('No pudimos cargar las actividades de práctica rápida.');
    } finally {
      this.loading.set(false);
    }
  }

  start(): void {
    void this.router.navigate(['/actividad/play']);
  }

  startRandom(): void {
    void this.router.navigate(['/actividad/play'], { queryParams: { mode: 'random' } });
  }
}
