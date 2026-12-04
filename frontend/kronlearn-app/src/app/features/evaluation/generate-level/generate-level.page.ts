import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { AiDisclosureBadgeComponent, BentoCardComponent } from '../../../design-system';
import { LoaderComponent } from '../../../shared/components/loader.component';
import { ToastService } from '../../../shared/services/toast.service';
import {
  EvaluationApi,
  GenerateLevelRequest,
  GenerateLevelResponse,
} from '../evaluation.api';

@Component({
  standalone: true,
  selector: 'app-evaluation-generate-level',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, LoaderComponent, BentoCardComponent, AiDisclosureBadgeComponent],
  templateUrl: './generate-level.page.html',
  styleUrls: ['./generate-level.page.css'],
})
export class GenerateLevelPage {
  private readonly api = inject(EvaluationApi);
  private readonly toast = inject(ToastService);

  topic = '';
  objectivesText = 'Comprender y aplicar los conceptos fundamentales';
  priorKnowledgeLevel: NonNullable<GenerateLevelRequest['prior_knowledge_level']> = 'beginner';
  questionCount = 5;

  readonly loading = signal(false);
  readonly errorMsg = signal<string | null>(null);
  readonly result = signal<GenerateLevelResponse | null>(null);

  async generate(): Promise<void> {
    const cleanTopic = this.topic.trim();
    if (cleanTopic.length < 2 || this.loading()) return;

    const objectives = this.objectivesText
      .split('\n')
      .map((o) => o.trim())
      .filter(Boolean);

    const dto: GenerateLevelRequest = {
      topic: cleanTopic,
      learning_objectives:
        objectives.length > 0 ? objectives : [`Aplicar fundamentos de ${cleanTopic}`],
      prior_knowledge_level: this.priorKnowledgeLevel,
      question_count: Math.min(20, Math.max(1, Number(this.questionCount) || 5)),
    };

    this.loading.set(true);
    this.errorMsg.set(null);
    this.result.set(null);

    try {
      const res = await firstValueFrom(this.api.generateLevel(dto));
      this.result.set(res);
      this.toast.success(`Se generaron ${res.questions.length} preguntas formativas.`);
    } catch {
      this.errorMsg.set('No se pudieron generar preguntas en este momento. Intenta nuevamente.');
      this.toast.error('Error al generar preguntas formativas.');
    } finally {
      this.loading.set(false);
    }
  }
}
