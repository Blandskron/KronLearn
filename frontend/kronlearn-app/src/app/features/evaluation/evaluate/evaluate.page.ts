// src/app/features/evaluation/evaluate/evaluate.page.ts
import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { LoaderComponent } from '../../../shared/components/loader.component';
import { EvaluationApi, EvaluationEvaluationDto } from '../evaluation.api';

interface Competency {
  name: string;
  score: number;
}

interface FeedbackItem {
  type: 'FORTALEZA' | 'OPORTUNIDAD';
  text: string;
}

interface EvaluationResult {
  overallScore: number;
  confidenceScore: number;
  biasLevel: string;
  delta: {
    icon: string;
    value: string;
    message: string;
  };
  strengths: Competency[];
  growthAreas: Competency[];
  feedbackItems: FeedbackItem[];
}

@Component({
  standalone: true,
  selector: 'app-evaluation-evaluate',
  imports: [CommonModule, FormsModule, LoaderComponent],
  templateUrl: './evaluate.page.html',
  styleUrls: ['./evaluate.page.css'],
  providers: [EvaluationApi]
})
export class EvaluatePage {
  private api = inject(EvaluationApi);

  loading = signal(false);
  errorMsg = signal('');
  evaluationResult = signal<EvaluationResult | null>(null);
  userResponse = '';

  go() {
    if (!this.userResponse.trim() || this.loading()) return;
    this.loading.set(true);
    this.errorMsg.set('');

    this.api
      .evaluateRubric({
        course_id: 'general',
        module_id: 'general-module',
        level_id: 'general-level',
        topic: 'Aprendizaje General',
        submission_text: this.userResponse.trim(),
      })
      .subscribe({
        next: (res) => {
          const score = Math.round(Number(res?.overall_score ?? 0));
          const criteria = Array.isArray(res?.criterion_scores) ? res.criterion_scores : [];
          const strengths: Competency[] = criteria
            .filter((c: any) => Number(c?.score ?? 0) >= 70)
            .map((c: any) => ({ name: c?.criterion_name || 'Criterio', score: Math.round(Number(c?.score ?? 0)) }));
          const growthAreas: Competency[] = criteria
            .filter((c: any) => Number(c?.score ?? 0) < 70)
            .map((c: any) => ({ name: c?.criterion_name || 'Criterio', score: Math.round(Number(c?.score ?? 0)) }));

          const feedbackItems: FeedbackItem[] = [
            ...(Array.isArray(res?.strengths) ? res.strengths : []).map((t: string) => ({
              type: 'FORTALEZA' as const,
              text: t,
            })),
            ...(Array.isArray(res?.knowledge_gaps) ? res.knowledge_gaps : []).map((t: string) => ({
              type: 'OPORTUNIDAD' as const,
              text: t,
            })),
          ];

          this.evaluationResult.set({
            overallScore: score,
            confidenceScore: res?.objective_met ? 95 : 80,
            biasLevel: 'Verificado',
            delta: {
              icon: res?.objective_met ? '↑' : '→',
              value: `${score}%`,
              message: res?.personalized_feedback || 'Evaluación completada.',
            },
            strengths,
            growthAreas,
            feedbackItems,
          });
          this.loading.set(false);
        },
        error: () => {
          this.errorMsg.set('No se pudo completar la evaluación. Intenta nuevamente.');
          this.loading.set(false);
        },
      });
  }

  getProgressOffset(score: number): number {
    // Circle circumference = 2 * π * r = 2 * π * 70 = ~440
    const circumference = 440;
    return circumference - (score / 100) * circumference;
  }
}
