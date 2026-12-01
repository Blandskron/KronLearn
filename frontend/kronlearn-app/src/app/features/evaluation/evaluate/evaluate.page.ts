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
  evaluationResult = signal<EvaluationResult | null>(null);
  userResponse = '';

  go() {
    const dto: EvaluationEvaluationDto = {
      user_ref: 'me',
      module_id: 'demo-module',
      user_response: this.userResponse
    };

    this.loading.set(true);
    this.api.evaluate(dto).subscribe({
      next: (res) => {
        // TODO: Parse real API response when backend is updated
        // For now, using mock data based on mockup
        this.evaluationResult.set(this.getMockEvaluationResult());
      },
      error: () => {
        // Show mock data even on error for demo purposes
        this.evaluationResult.set(this.getMockEvaluationResult());
      },
      complete: () => this.loading.set(false)
    });
  }

  getProgressOffset(score: number): number {
    // Circle circumference = 2 * π * r = 2 * π * 70 = ~440
    const circumference = 440;
    return circumference - (score / 100) * circumference;
  }

  private getMockEvaluationResult(): EvaluationResult {
    return {
      overallScore: 75,
      confidenceScore: 92,
      biasLevel: '0.18',
      delta: {
        icon: '↑',
        value: '+12',
        message: 'Excelente progreso. Has mejorado un 19% en Comunicación y un 15% en Pensamiento Crítico. Tu capacidad para estructurar argumentos ha aumentado significativamente.'
      },
      strengths: [
        { name: 'Comunicación', score: 88 },
        { name: 'Pensamiento Crítico', score: 82 },
        { name: 'Creatividad', score: 79 }
      ],
      growthAreas: [
        { name: 'Resolución de Problemas', score: 65 },
        { name: 'Análisis de Datos', score: 58 }
      ],
      feedbackItems: [
        {
          type: 'FORTALEZA',
          text: 'Tu respuesta demuestra una comprensión profunda del tema. La estructura lógica y la claridad en la presentación son excelentes.'
        },
        {
          type: 'FORTALEZA',
          text: 'Has incorporado ejemplos concretos que refuerzan tus argumentos. Esto muestra una aplicación práctica del conocimiento.'
        },
        {
          type: 'OPORTUNIDAD',
          text: 'Considera explorar perspectivas alternativas en tu análisis. Incluir diferentes puntos de vista enriquecerá tu respuesta.'
        },
        {
          type: 'OPORTUNIDAD',
          text: 'Podrías profundizar más en las implicaciones a largo plazo. Añadir este nivel de análisis fortalecería tu argumento.'
        }
      ]
    };
  }
}
