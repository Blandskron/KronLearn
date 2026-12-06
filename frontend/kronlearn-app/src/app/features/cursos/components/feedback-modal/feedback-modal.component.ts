import {
  AfterViewInit,
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  OnDestroy,
  computed,
  input,
  output,
  viewChild,
} from '@angular/core';
import type { EvaluacionResponse, Pregunta } from '../../cursos.api';

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * Resultado de un intento, en pantalla (nunca en la URL). Muestra solo lo que envió learning-paths: puntaje,
 * umbral, comentario y qué preguntas fallaron con su explicación. Al aprobar el último nivel celebra el cierre
 * del curso y ofrece el certificado si ya existe. Diálogo modal: foco atrapado, Escape cierra y el foco vuelve
 * al control que lo abrió.
 */
@Component({
  standalone: true,
  selector: 'app-feedback-modal',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './feedback-modal.component.html',
  styleUrls: ['./feedback-modal.component.css'],
  host: {
    '(document:keydown.escape)': 'closed.emit()',
    '(keydown.tab)': 'trapFocus($event)',
    '(keydown.shift.tab)': 'trapFocus($event)',
  },
})
export class FeedbackModalComponent implements AfterViewInit, OnDestroy {
  readonly result = input.required<EvaluacionResponse>();
  readonly preguntas = input<Pregunta[]>([]);

  /** No se llama `close` para no chocar con el evento nativo del DOM. */
  readonly closed = output<void>();
  readonly reviewLesson = output<void>();
  readonly goToProgress = output<void>();
  readonly continueCourse = output<void>();
  readonly openCertificate = output<string>();

  private readonly heading = viewChild<ElementRef<HTMLElement>>('heading');
  private readonly dialog = viewChild<ElementRef<HTMLElement>>('dialog');
  private readonly opener: HTMLElement | null =
    typeof document !== 'undefined' && document.activeElement instanceof HTMLElement ? document.activeElement : null;

  readonly courseCompleted = computed(() => this.result().passed && this.result().course_completed);
  readonly title = computed(() => {
    if (this.courseCompleted()) return '¡Completaste el curso!';
    return this.result().passed ? 'Nivel aprobado' : 'Nivel no aprobado todavía';
  });
  readonly gap = computed(() => Math.max(0, Math.round((this.result().threshold - this.result().score) * 10) / 10));
  readonly correctCount = computed(() => this.result().question_results.filter((r) => r.correct).length);
  readonly failed = computed(() => {
    const prompts = new Map(this.preguntas().map((p) => [String(p.id), p.pregunta]));
    return this.result()
      .question_results.filter((r) => !r.correct)
      .map((r) => ({ ...r, prompt: prompts.get(r.question_id) ?? 'Pregunta del nivel' }));
  });

  ngAfterViewInit(): void {
    this.heading()?.nativeElement.focus();
  }

  ngOnDestroy(): void {
    if (this.opener?.isConnected) this.opener.focus();
  }

  trapFocus(event: Event): void {
    const root = this.dialog()?.nativeElement;
    if (!root || !(event instanceof KeyboardEvent)) return;
    const items = Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE));
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    const active = document.activeElement;
    if (event.shiftKey && (active === first || !root.contains(active))) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && (active === last || !root.contains(active))) {
      event.preventDefault();
      first.focus();
    }
  }
}
