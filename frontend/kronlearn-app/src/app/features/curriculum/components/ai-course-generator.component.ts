import { HttpClient } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../../core/config/environment.token';
import { AiDisclosureBadgeComponent, BadgeComponent, BentoCardComponent } from '../../../design-system';
import { ToastService } from '../../../shared/services/toast.service';
import { CourseBlueprint, CurriculumApi, GenerateRouteRequest } from '../curriculum.api';

@Component({
  selector: 'kl-ai-course-generator',
  standalone: true,
  imports: [FormsModule, BentoCardComponent, BadgeComponent, AiDisclosureBadgeComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <kl-bento-card
      title="Generador Universal de Cursos con IA"
      subtitle="Aprende cualquier temática: programación, matemáticas, idiomas, ciencias, finanzas o liderazgo."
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
          minlength="2"
          [(ngModel)]="topic"
          placeholder="¿Qué quieres dominar hoy? Ej: Rust asíncrono, Cálculo, Inglés técnico..."
          required
        />

        <select name="priorKnowledgeLevel" [(ngModel)]="priorKnowledgeLevel" aria-label="Nivel de conocimiento previo">
          <option value="none">Sin experiencia</option>
          <option value="beginner">Principiante</option>
          <option value="intermediate">Intermedio</option>
          <option value="advanced">Avanzado</option>
        </select>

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

        <button
          type="submit"
          class="btn btn-primary"
          [disabled]="generating() || topic.trim().length < 2"
        >
          {{ generating() ? 'Diseñando curso...' : 'Diseñar ruta adaptativa' }}
        </button>
      </form>

      @if (pendingBlueprint(); as bp) {
        <div class="kl-retry-bar" role="status" aria-live="polite">
          <span>La ruta "{{ bp.title }}" se diseñó, pero falló su activación.</span>
          <button type="button" class="btn btn-secondary" (click)="retryMaterialize()" [disabled]="generating()">
            Reintentar activación
          </button>
        </div>
      }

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
    [card-actions] { flex-shrink: 0; }
    .kl-gen-form {
      display: flex;
      flex-wrap: wrap;
      gap: var(--space-3);
      margin-bottom: var(--space-4);
    }
    .kl-gen-form input,
    .kl-gen-form select {
      min-height: var(--kl-input-height);
      padding: 0 var(--space-4);
      border-radius: var(--kl-input-radius);
      border: 2px solid var(--kl-input-border);
      background: var(--kl-input-bg);
      color: var(--text-primary);
      font-family: var(--font-sans);
      font-weight: var(--kl-weight-bold);
    }
    .kl-gen-form input:focus,
    .kl-gen-form select:focus {
      border-color: var(--kl-input-focus-border);
      background: var(--bg-surface);
    }
    .kl-gen-form input:focus-visible,
    .kl-gen-form select:focus-visible {
      outline: 3px solid var(--focus-color);
      outline-offset: 2px;
    }
    .kl-gen-form input {
      flex: 1 1 100%;
      min-width: 240px;
      font-size: var(--kl-text-base);
    }
    .kl-gen-form select {
      flex: 1 1 150px;
    }
    .kl-gen-form .btn {
      flex: 1 1 220px;
    }
    .kl-retry-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-3);
      padding: var(--space-3) var(--space-4);
      margin-bottom: var(--space-4);
      border-radius: var(--radius-md);
      border: 2px solid var(--kl-yellow-400);
      background: var(--tint-warning);
      color: var(--text-primary);
      font-size: var(--kl-text-sm);
      font-weight: var(--kl-weight-bold);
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
      cursor: pointer;
      border-radius: var(--radius-full);
      transition: transform var(--transition-fast);
    }
    .kl-chip:hover { transform: translateY(-1px); }
    .kl-chip:active { transform: translateY(1px); }
    .kl-chip:focus-visible {
      outline: 3px solid var(--focus-color);
      outline-offset: 2px;
    }
    .kl-sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
    }
    @media (max-width: 420px) {
      .kl-gen-form input,
      .kl-gen-form select,
      .kl-gen-form button {
        width: 100%;
        min-width: 0;
      }
    }
  `],
})
export class AiCourseGeneratorComponent {
  private readonly router = inject(Router);
  private readonly http = inject(HttpClient);
  private readonly endpoints = inject(ENV_SERVICES);
  private readonly curriculumApi = inject(CurriculumApi);
  private readonly toast = inject(ToastService);

  readonly generating = signal(false);
  readonly pendingBlueprint = signal<CourseBlueprint | null>(null);
  topic = '';
  priorKnowledgeLevel: GenerateRouteRequest['prior_knowledge_level'] = 'beginner';
  pace: GenerateRouteRequest['pace'] = 'moderate';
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
    if (clean.length < 2 || this.generating()) return;
    this.generating.set(true);
    this.pendingBlueprint.set(null);

    let blueprint: CourseBlueprint;
    try {
      blueprint = await firstValueFrom(
        this.curriculumApi.generateRoute({
          topic: clean,
          learning_goals: [`Dominar ${clean}`],
          prior_knowledge_level: this.priorKnowledgeLevel,
          pace: this.pace,
          language: this.language,
        })
      );
    } catch {
      this.toast.error('No se pudo diseñar el curso en este momento. Intenta nuevamente.');
      this.generating.set(false);
      return;
    }

    await this.materializeBlueprint(blueprint, clean);
  }

  async retryMaterialize(): Promise<void> {
    const blueprint = this.pendingBlueprint();
    if (!blueprint || this.generating()) return;
    this.generating.set(true);
    await this.materializeBlueprint(blueprint, blueprint.topic);
  }

  private async materializeBlueprint(blueprint: CourseBlueprint, topicLabel: string): Promise<void> {
    try {
      await firstValueFrom(
        // learning-paths pide el blueprint a curriculum: el navegador solo indica qué curso activar.
        this.http.post(`${this.endpoints.levels}/api/v1/levels/courses/materialize`, { course_id: blueprint.course_id })
      );
      this.pendingBlueprint.set(null);
      this.toast.success(`Curso "${topicLabel}" creado y listo para comenzar`);
      void this.router.navigate(['/cursos/list']);
    } catch {
      this.pendingBlueprint.set(blueprint);
      this.toast.error('El diseño se guardó, pero no se pudo activar el curso. Puedes reintentar.');
    } finally {
      this.generating.set(false);
    }
  }
}
