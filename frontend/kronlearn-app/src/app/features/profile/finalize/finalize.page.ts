import { ChangeDetectionStrategy, Component, OnInit, computed, inject } from '@angular/core';
import { Router } from '@angular/router';
import { BadgeComponent, BentoCardComponent, KlAuthLayoutComponent, KlIconComponent } from '../../../design-system';
import { ProfileStore } from '../profile.store';

const LEVEL_LABELS: Record<string, string> = {
  none: 'Sin conocimientos previos',
  beginner: 'Principiante',
  intermediate: 'Intermedio',
  advanced: 'Avanzado',
};
const PACE_LABELS: Record<string, string> = { relaxed: 'Tranquilo', moderate: 'Moderado', intensive: 'Intensivo' };

@Component({
  standalone: true,
  selector: 'app-profile-finalize',
  imports: [KlAuthLayoutComponent, BentoCardComponent, BadgeComponent, KlIconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './finalize.page.html',
  styleUrls: ['./finalize.page.css'],
})
export class FinalizePage implements OnInit {
  private readonly router = inject(Router);
  private readonly store = inject(ProfileStore);

  readonly profile = this.store.profile;
  readonly summary = computed(
    () => this.store.feedback()?.diagnostic_summary ?? 'Tu diagnóstico quedó registrado. Ya podemos personalizar tu ruta.'
  );
  readonly focus = computed(() => this.store.feedback()?.recommended_starting_focus ?? []);
  readonly level = computed(() => LEVEL_LABELS[this.profile()?.prior_knowledge_level ?? ''] ?? '');
  readonly pace = computed(() => PACE_LABELS[this.profile()?.pace ?? ''] ?? '');

  async ngOnInit(): Promise<void> {
    // Si se recarga la página, el feedback en memoria se pierde: se vuelve a leer el perfil.
    if (!this.profile()) await this.store.load(true);
    if (!this.store.isDiagnosed()) {
      await this.router.navigateByUrl((await this.store.pendingRoute()) ?? '/dashboard');
    }
  }

  startJourney(): void {
    void this.router.navigate(['/cursos/list']);
  }

  goToDashboard(): void {
    void this.router.navigateByUrl('/dashboard');
  }
}
