import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';

export interface FeedbackData {
  score: number;
  threshold: number;
  strengths: { area: string; detail: string }[];
  growthAreas: { area: string; detail: string }[];
  recommendations: { title: string; desc: string }[];
  feedback: string;
}

@Component({
  standalone: true,
  selector: 'app-feedback-modal',
  imports: [CommonModule],
  templateUrl: './feedback-modal.component.html',
  styleUrls: ['./feedback-modal.component.css']
})
export class FeedbackModalComponent {
  @Input() feedbackData: FeedbackData = {
    score: 68,
    threshold: 75,
    strengths: [
      { area: 'Pensamiento analítico', detail: '23% por encima del promedio del grupo' },
      { area: 'Capacidad de síntesis', detail: 'Excelente en actividades de reflexión' },
      { area: 'Participación activa', detail: '92% de asistencia' }
    ],
    growthAreas: [
      { area: 'Aplicación práctica', detail: 'Profundizar en ejemplos concretos (+15% efectividad)' },
      { area: 'Argumentación estructurada', detail: 'Fortalecer el uso de frameworks de análisis' }
    ],
    recommendations: [
      { title: 'Sigue tu ruta', desc: 'He preparado 3 micro-actividades específicas que fortalecerán exactamente las áreas identificadas. Sigue avanzando para comenzar.' },
      { title: 'Formato micro-learning', desc: 'Cada actividad toma 5-7 minutos. Completa las 3 y estarás listo para el siguiente nivel. El análisis predictivo indica 85% de probabilidad de éxito.' }
    ],
    feedback: 'Los datos muestran un progreso sólido en tu desarrollo. Has demostrado habilidades significativas que son la base para el siguiente nivel.'
  };

  /** No se llama `close` para no chocar con el evento nativo del DOM. */
  @Output() closed = new EventEmitter<void>();
  @Output() startActivitiesEvent = new EventEmitter<void>();
  @Output() goToDashboardEvent = new EventEmitter<void>();

  closeModal() {
    this.closed.emit();
  }

  onStartActivities() {
    this.startActivitiesEvent.emit();
  }

  onGoToDashboard() {
    this.goToDashboardEvent.emit();
  }
}
