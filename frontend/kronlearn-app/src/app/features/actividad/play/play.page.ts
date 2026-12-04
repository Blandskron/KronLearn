import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import {
  CdkDragDrop,
  DragDropModule,
  moveItemInArray,
  transferArrayItem,
} from '@angular/cdk/drag-drop';
import {
  BadgeComponent,
  BentoCardComponent,
  ProgressTrackerComponent,
  StateViewComponent,
} from '../../../design-system';
import { ActividadApi, Training } from '../actividad.api';

interface Option {
  key: string;
  text: string;
}

@Component({
  standalone: true,
  selector: 'actividad-play-page',
  templateUrl: './play.page.html',
  styleUrls: ['./play.page.css'],
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    RouterLink,
    DragDropModule,
    BentoCardComponent,
    BadgeComponent,
    ProgressTrackerComponent,
    StateViewComponent,
  ],
})
export class ActividadPlayPage implements OnInit {
  private readonly api = inject(ActividadApi);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);

  private activeTimer: ReturnType<typeof setTimeout> | null = null;

  readonly activities = signal<Training[]>([]);
  readonly currentIndex = signal(0);
  readonly loading = signal(true);
  readonly errorMsg = signal('');
  readonly feedback = signal('');
  readonly feedbackTone = signal<'idle' | 'correct' | 'wrong'>('idle');
  readonly checking = signal(false);

  options: Option[] = [];
  answer: Option[] = [];

  readonly current = computed<Training | null>(
    () => this.activities()[this.currentIndex()] ?? null
  );

  constructor() {
    this.destroyRef.onDestroy(() => {
      if (this.activeTimer !== null) {
        clearTimeout(this.activeTimer);
        this.activeTimer = null;
      }
    });
  }

  ngOnInit(): void {
    void this.loadActivities();
  }

  async loadActivities(): Promise<void> {
    this.loading.set(true);
    this.errorMsg.set('');
    try {
      const mode = this.route.snapshot.queryParamMap.get('mode');
      const topic = this.route.snapshot.queryParamMap.get('topic') ?? undefined;
      const data =
        mode === 'random'
          ? [await this.api.getRandom(topic)]
          : await this.api.getAll({ topic });
      this.activities.set(data);
      if (data.length > 0) {
        this.resetForCurrent();
      } else {
        this.feedback.set('No hay actividades disponibles en este momento.');
      }
    } catch {
      this.errorMsg.set('No pudimos cargar las actividades interactivas.');
    } finally {
      this.loading.set(false);
    }
  }

  private resetForCurrent(): void {
    const c = this.current();
    if (!c) return;
    this.options = [
      { key: 'A', text: c.option_a },
      { key: 'B', text: c.option_b },
      { key: 'C', text: c.option_c },
      { key: 'D', text: c.option_d },
    ];
    this.answer = [];
    this.feedback.set('');
    this.feedbackTone.set('idle');
  }

  drop(event: CdkDragDrop<Option[]>): void {
    if (this.checking()) return;
    if (event.previousContainer === event.container) {
      moveItemInArray(event.container.data, event.previousIndex, event.currentIndex);
      return;
    }

    if (event.container.id === 'answerList' && this.answer.length >= 1) return;

    transferArrayItem(
      event.previousContainer.data,
      event.container.data,
      event.previousIndex,
      event.currentIndex
    );

    if (event.container.id === 'answerList') {
      const picked = this.answer[0];
      if (!picked) return;
      void this.evaluatePicked(picked);
    }
  }

  selectOption(option: Option): void {
    if (!this.current() || this.checking()) return;
    this.answer = [option];
    this.options = this.options.filter((o) => o.key !== option.key);
    void this.evaluatePicked(option);
  }

  private schedule(fn: () => void, ms: number): void {
    if (this.activeTimer !== null) clearTimeout(this.activeTimer);
    this.activeTimer = setTimeout(() => {
      this.activeTimer = null;
      fn();
    }, ms);
  }

  private async evaluatePicked(picked: Option): Promise<void> {
    const curr = this.current();
    if (!curr) return;
    this.checking.set(true);
    let isCorrect = false;
    let correctOption = curr.correct_option ?? '';
    try {
      if (curr.correct_option) {
        isCorrect = picked.key.toUpperCase() === curr.correct_option.toUpperCase();
      } else {
        const res = await this.api.checkAnswer(curr.id, picked.key);
        isCorrect = res.correct;
        correctOption = res.correct_option;
      }
    } catch {
      if (this.answer.length > 0) {
        transferArrayItem(this.answer, this.options, 0, this.options.length);
      }
      this.feedbackTone.set('wrong');
      this.feedback.set('No se pudo validar tu respuesta. Intenta nuevamente.');
      this.checking.set(false);
      return;
    }

    if (isCorrect) {
      this.feedbackTone.set('correct');
      this.feedback.set('¡Excelente! Respuesta correcta.');
      this.schedule(() => {
        this.checking.set(false);
        this.next();
      }, 900);
    } else {
      this.feedbackTone.set('wrong');
      const hint = correctOption ? ` La opción correcta es ${correctOption}.` : '';
      this.feedback.set(`Respuesta incorrecta.${hint} Inténtalo otra vez.`);
      this.schedule(() => {
        if (this.answer.length > 0) {
          transferArrayItem(this.answer, this.options, 0, this.options.length);
        }
        this.feedback.set('');
        this.feedbackTone.set('idle');
        this.checking.set(false);
      }, 850);
    }
  }

  next(): void {
    if (this.currentIndex() < this.activities().length - 1) {
      this.currentIndex.update((i) => i + 1);
      this.resetForCurrent();
    } else {
      this.feedbackTone.set('correct');
      this.feedback.set('Has completado todas las actividades.');
      this.schedule(() => {
        void this.router.navigate(['/dashboard']);
      }, 1200);
    }
  }
}
