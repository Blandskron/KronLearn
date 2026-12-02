import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { AiDisclosureBadgeComponent, BadgeComponent, BentoCardComponent } from '../../../design-system';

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

        <button type="submit" class="btn btn-primary">Diseñar ruta adaptativa</button>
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

  topic = '';
  pace: 'relaxed' | 'moderate' | 'intensive' = 'moderate';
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

  launchCourse(): void {
    const clean = this.topic.trim();
    if (!clean) return;
    void this.router.navigate(['/profile/init'], {
      queryParams: { topic: clean, pace: this.pace },
    });
  }
}
