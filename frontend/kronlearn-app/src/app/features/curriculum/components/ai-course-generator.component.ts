import { HttpClient } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../../core/config/environment.token';
import { AiDisclosureBadgeComponent, BadgeComponent, BentoCardComponent } from '../../../design-system';
import { ToastService } from '../../../shared/services/toast.service';

@Component({
  selector: 'kl-ai-course-generator',
  standalone: true,
  imports: [FormsModule, BentoCardComponent, BadgeComponent, AiDisclosureBadgeComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <kl-bento-card
      title="Generador Universal de Cursos con IA"
      subtitle="Aprende cualquier temática: programación, matemáticas, idiomas, ciencias, finanzas o liderazgo."
      [glass]="true"
    >
      <div card-actions>
        <kl-ai-badge />
      </div>

      <form class="kl-gen-form" (ngSubmit)="launchCourse()">
        <label for="kl-topic-input" class="kl-sr-only">Temática a aprender</label>
        <input
          id="kl-topic-input"
          name="topic"
          type="text"
          [(ngModel)]="topic"
          placeholder="¿Qué quieres dominar hoy? Ej: Rust asíncrono, Cálculo, Inglés técnico..."
          required
        />

        <select name="pace" [(ngModel)]="pace" aria-label="Ritmo de aprendizaje">
          <option value="relaxed">Ritmo pausado</option>
          <option value="moderate">Ritmo equilibrado</option>
          <option value="intensive">Ritmo intensivo</option>
        </select>

        <select name="language" [(ngModel)]="language" aria-label="Idioma del curso">
          @for (lang of languages; track lang.code) {
            <option [value]="lang.code">{{ lang.label }}</option>
          }
        </select>

        <button type="submit" class="btn btn-primary" [disabled]="generating()">
          {{ generating() ? 'Diseñando curso...' : 'Diseñar ruta adaptativa' }}
        </button>
      </form>

      <div class="kl-topic-chips" aria-label="Temáticas sugeridas">
        @for (preset of presets; track preset) {
          <button type="button" class="kl-chip" (click)="selectPreset(preset)">
            <kl-badge tone="cyan">{{ preset }}</kl-badge>
          </button>
        }
      </div>
    </kl-bento-card>
  `,
  styles: [`
    .kl-gen-form {
      display: flex;
      flex-wrap: wrap;
      gap: var(--space-3);
      margin-bottom: var(--space-4);
    }
    .kl-gen-form input,
    .kl-gen-form select {
      padding: var(--space-3) var(--space-4);
      border-radius: var(--radius-md);
      border: 1px solid var(--border-subtle);
      background: var(--bg-canvas);
      color: var(--text-primary);
      font-family: var(--font-sans);
    }
    .kl-gen-form input {
      flex: 1;
      min-width: 240px;
    }
    .kl-topic-chips {
      display: flex;
      flex-wrap: wrap;
      gap: var(--space-2);
    }
    .kl-chip {
      background: transparent;
      border: none;
      padding: 0;
    }
    .kl-sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
    }
  `],
})
export class AiCourseGeneratorComponent {
  private readonly router = inject(Router);
  private readonly http = inject(HttpClient);
  private readonly endpoints = inject(ENV_SERVICES);
  private readonly toast = inject(ToastService);

  readonly generating = signal(false);
  topic = '';
  pace: 'relaxed' | 'moderate' | 'intensive' = 'moderate';
  language = 'es';
  readonly languages = [
    { code: 'es', label: 'Español' },
    { code: 'en', label: 'English' },
    { code: 'pt', label: 'Português' },
    { code: 'fr', label: 'Français' },
    { code: 'de', label: 'Deutsch' },
    { code: 'it', label: 'Italiano' },
  ];
  readonly presets = [
    'Inteligencia Artificial',
    'Programación en Python',
    'Matemáticas Aplicadas',
    'Inglés de Negocios',
    'Finanzas Personales',
  ];

  selectPreset(value: string): void {
    this.topic = value;
  }

  async launchCourse(): Promise<void> {
    const clean = this.topic.trim();
    if (!clean || this.generating()) return;
    this.generating.set(true);
    try {
      const blueprint = await firstValueFrom(
        this.http.post(`${this.endpoints.curriculum}/api/v1/curriculum/routes/generate`, {
          topic: clean,
          learning_goals: [`Dominar ${clean}`],
          prior_knowledge_level: 'beginner',
          pace: this.pace,
          language: this.language,
        })
      );
      await firstValueFrom(
        this.http.post(`${this.endpoints.levels}/api/v1/levels/courses/materialize`, blueprint)
      );
      this.toast.success(`Curso "${clean}" creado y listo para comenzar`);
      void this.router.navigate(['/cursos/list']);
    } catch {
      this.toast.error('No se pudo generar el curso en este momento. Intenta nuevamente.');
    } finally {
      this.generating.set(false);
    }
  }
}
