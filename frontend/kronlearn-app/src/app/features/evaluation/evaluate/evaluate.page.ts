import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { AiDisclosureBadgeComponent, BadgeComponent, BentoCardComponent } from '../../../design-system';
import { LoaderComponent } from '../../../shared/components/loader.component';
import { EvaluationApi, EvaluationSignalResponse } from '../evaluation.api';
import { RubricCriterionView, RubricViewerComponent } from '../components/rubric-viewer.component';

interface Competency {
  name: string;
  score: number;
}

interface FeedbackItem {
  type: 'FORTALEZA' | 'OPORTUNIDAD';
  text: string;
}

interface EvaluationResult {
  evaluationId: string;
  overallScore: number;
  objectiveMet: boolean;
  summary: string;
  strengths: Competency[];
  growthAreas: Competency[];
  feedbackItems: FeedbackItem[];
  rubricCriteria: RubricCriterionView[];
}

@Component({
  standalone: true,
  selector: 'app-evaluation-evaluate',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    DatePipe,
    FormsModule,
    LoaderComponent,
    BentoCardComponent,
    BadgeComponent,
    AiDisclosureBadgeComponent,
    RubricViewerComponent,
  ],
  templateUrl: './evaluate.page.html',
  styleUrls: ['./evaluate.page.css'],
})
export class EvaluatePage implements OnInit {
  private readonly api = inject(EvaluationApi);

  readonly loading = signal(false);
  readonly loadingHistory = signal(false);
  readonly errorMsg = signal('');
  readonly evaluationResult = signal<EvaluationResult | null>(null);
  readonly history = signal<EvaluationSignalResponse[]>([]);
  topic = 'Aprendizaje General';
  userResponse = '';

  ngOnInit(): void {
    void this.loadHistory();
  }

  async loadHistory(): Promise<void> {
    this.loadingHistory.set(true);
    try {
      const items = await firstValueFrom(this.api.getMyEvaluations(10, 0));
      this.history.set(items);
    } catch {
      this.history.set([]);
    } finally {
      this.loadingHistory.set(false);
    }
  }

  async go(): Promise<void> {
    if (!this.userResponse.trim() || this.loading()) return;
    this.loading.set(true);
    this.errorMsg.set('');

    try {
      const res: EvaluationSignalResponse = await firstValueFrom(
        this.api.evaluateRubric({
          course_id: 'general',
          module_id: 'general-module',
          level_id: 'general-level',
          topic: this.topic.trim() || 'Aprendizaje General',
          submission_text: this.userResponse.trim(),
        })
      );
      const score = Math.round(Number(res.overall_score ?? 0));
      const criteria = Array.isArray(res.criterion_scores) ? res.criterion_scores : [];
      const weight = criteria.length > 0 ? 1 / criteria.length : 1;

      const strengths: Competency[] = criteria
        .filter((c) => Number(c.score ?? 0) >= 70)
        .map((c) => ({ name: c.criterion_name || 'Criterio', score: Math.round(Number(c.score ?? 0)) }));
      const growthAreas: Competency[] = criteria
        .filter((c) => Number(c.score ?? 0) < 70)
        .map((c) => ({ name: c.criterion_name || 'Criterio', score: Math.round(Number(c.score ?? 0)) }));

      const rubricCriteria: RubricCriterionView[] = criteria.map((c) => ({
        name: c.criterion_name || 'Criterio',
        description: c.justification || c.achieved_level || '',
        weight,
        score: Math.round(Number(c.score ?? 0)),
      }));

      const feedbackItems: FeedbackItem[] = [
        ...(Array.isArray(res.strengths) ? res.strengths : []).map((t) => ({
          type: 'FORTALEZA' as const,
          text: t,
        })),
        ...(Array.isArray(res.knowledge_gaps) ? res.knowledge_gaps : []).map((t) => ({
          type: 'OPORTUNIDAD' as const,
          text: t,
        })),
      ];

      this.evaluationResult.set({
        evaluationId: res.evaluation_id,
        overallScore: score,
        objectiveMet: Boolean(res.objective_met),
        summary: res.personalized_feedback || 'Evaluación completada.',
        strengths,
        growthAreas,
        feedbackItems,
        rubricCriteria,
      });
      await this.loadHistory();
    } catch {
      this.errorMsg.set('No se pudo completar la evaluación. Intenta nuevamente.');
    } finally {
      this.loading.set(false);
    }
  }
}
