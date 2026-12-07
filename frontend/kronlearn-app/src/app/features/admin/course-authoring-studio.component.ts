import { HttpClient } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { BadgeComponent, BentoCardComponent } from '../../design-system';
import { ToastService } from '../../shared/services/toast.service';

@Component({
  selector: 'kl-course-authoring-studio',
  standalone: true,
  imports: [FormsModule, BentoCardComponent, BadgeComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <kl-bento-card
      title="Estudio de Creación Asistida"
      subtitle="Crea cursos, niveles y preguntas sin manipular JSON crudo."
    >
      <div card-actions>
        <kl-badge tone="emerald">Autoría Visual</kl-badge>
      </div>

      <form class="kl-studio-form" (ngSubmit)="publishCourse()">
        <label for="studio-topic">Temática</label>
        <input id="studio-topic" name="topic" [(ngModel)]="topic" placeholder="Ej: Arquitectura Limpia" required />

        <label for="studio-title">Título del curso</label>
        <input id="studio-title" name="title" [(ngModel)]="title" placeholder="Ej: Diseño Modular en Python" required />

        <label for="studio-lvl">Título del Nivel 1</label>
        <input id="studio-lvl" name="levelTitle" [(ngModel)]="levelTitle" placeholder="Ej: Principios SOLID" required />

        <label for="studio-q">Pregunta de evaluación</label>
        <input id="studio-q" name="questionPrompt" [(ngModel)]="questionPrompt" placeholder="Pregunta formativa..." required />

        <div class="kl-studio-opts">
          <input name="optA" [(ngModel)]="optA" placeholder="Opción A (Correcta)" required aria-label="Opción A" />
          <input name="optB" [(ngModel)]="optB" placeholder="Opción B" required aria-label="Opción B" />
        </div>

        <button type="submit" class="btn btn-primary" [disabled]="saving()">
          {{ saving() ? 'Publicando...' : 'Publicar curso en catálogo' }}
        </button>
      </form>
    </kl-bento-card>
  `,
  styles: [`
    .kl-studio-form { display: grid; gap: 10px; }
    .kl-studio-form input {
      padding: 8px 10px; border-radius: 8px;
      border: 1px solid var(--border-subtle, var(--border-subtle));
      background: var(--surface-elevated, var(--bg-canvas)); color: inherit;
    }
    .kl-studio-opts { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  `],
})
export class CourseAuthoringStudioComponent {
  private readonly http = inject(HttpClient);
  private readonly endpoints = inject(ENV_SERVICES);
  private readonly toast = inject(ToastService);

  readonly saving = signal(false);
  topic = '';
  title = '';
  levelTitle = '';
  questionPrompt = '';
  optA = '';
  optB = '';

  async publishCourse(): Promise<void> {
    if (!this.topic.trim() || !this.title.trim() || !this.levelTitle.trim() || !this.questionPrompt.trim() || this.saving()) {
      return;
    }
    this.saving.set(true);
    try {
      await firstValueFrom(
        this.http.post(`${this.endpoints.levels}/api/v1/levels/courses`, {
          topic: this.topic.trim(),
          title: this.title.trim(),
          description: `Curso creado desde el Estudio de Autoría (${this.topic.trim()}).`,
          levels: [
            {
              order_index: 1,
              title: this.levelTitle.trim(),
              learning_objectives: [`Dominar ${this.levelTitle.trim()}`],
              passing_threshold: 70.0,
              questions: [
                {
                  prompt: this.questionPrompt.trim(),
                  options: { A: this.optA.trim() || 'Opción A', B: this.optB.trim() || 'Opción B' },
                  correct_option: 'A',
                },
              ],
            },
          ],
        })
      );
      this.toast.success(`Curso "${this.title}" publicado correctamente`);
      this.topic = '';
      this.title = '';
      this.levelTitle = '';
      this.questionPrompt = '';
      this.optA = '';
      this.optB = '';
    } catch {
      this.toast.error('No se pudo publicar el curso.');
    } finally {
      this.saving.set(false);
    }
  }
}
