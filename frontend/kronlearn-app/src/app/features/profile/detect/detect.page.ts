import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  OnInit,
  computed,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { KlAuthLayoutComponent, StateViewComponent } from '../../../design-system';
import { DiagnosticOption, Scenario } from '../models';
import { ProfileApi, profileErrorCode } from '../profile.api';
import { ProfileStore } from '../profile.store';

@Component({
  standalone: true,
  selector: 'app-profile-detect',
  imports: [KlAuthLayoutComponent, StateViewComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './detect.page.html',
  styleUrls: ['./detect.page.css'],
})
export class DetectPage implements OnInit {
  private readonly api = inject(ProfileApi);
  private readonly store = inject(ProfileStore);
  private readonly router = inject(Router);
  private readonly heading = viewChild<ElementRef<HTMLElement>>('questionHeading');

  readonly state = signal<'loading' | 'ready' | 'error'>('loading');
  readonly scenarios = signal<Scenario[]>([]);
  readonly index = signal(0);
  readonly answers = signal<Record<string, DiagnosticOption>>({});
  readonly submitting = signal(false);
  readonly errorMessage = signal('');

  readonly current = computed(() => this.scenarios()[this.index()] ?? null);
  readonly total = computed(() => this.scenarios().length);
  readonly isLast = computed(() => this.index() === this.total() - 1);
  readonly currentAnswer = computed(() => {
    const scenario = this.current();
    return scenario ? this.answers()[scenario.id] ?? null : null;
  });
  readonly progress = computed(() => (this.total() ? Math.round(((this.index() + 1) / this.total()) * 100) : 0));

  ngOnInit(): void {
    void this.load();
  }

  async load(): Promise<void> {
    this.state.set('loading');
    try {
      const diagnostic = await firstValueFrom(this.api.diagnostic());
      if (diagnostic.status === 'diagnosed') {
        await this.router.navigateByUrl('/dashboard');
        return;
      }
      this.scenarios.set([...diagnostic.scenarios].sort((a, b) => a.order_index - b.order_index));
      this.state.set('ready');
    } catch (err) {
      if (profileErrorCode(err) === 'profile_not_found') {
        await this.router.navigateByUrl('/profile/init');
        return;
      }
      this.state.set('error');
    }
  }

  options(scenario: Scenario): { value: DiagnosticOption; text: string }[] {
    return [
      { value: 'A', text: scenario.option_a },
      { value: 'B', text: scenario.option_b },
      { value: 'C', text: scenario.option_c },
    ];
  }

  choose(option: DiagnosticOption): void {
    const scenario = this.current();
    if (!scenario) return;
    this.answers.update((prev) => ({ ...prev, [scenario.id]: option }));
    this.errorMessage.set('');
  }

  back(): void {
    if (this.index() === 0) return;
    this.index.update((i) => i - 1);
    this.focusQuestion();
  }

  next(): void {
    if (!this.currentAnswer()) {
      this.errorMessage.set('Elige una opción para continuar.');
      return;
    }
    if (this.isLast()) {
      void this.submit();
      return;
    }
    this.index.update((i) => i + 1);
    this.focusQuestion();
  }

  private async submit(): Promise<void> {
    this.submitting.set(true);
    this.errorMessage.set('');
    try {
      const answers = this.scenarios().map((s) => ({ scenario_id: s.id, selected_option: this.answers()[s.id] }));
      const feedback = await firstValueFrom(this.api.submitAnswers(answers));
      this.store.setFeedback(feedback);
      await this.router.navigateByUrl('/profile/finalize');
    } catch (err) {
      const code = profileErrorCode(err);
      if (code === 'already_diagnosed') {
        await this.router.navigateByUrl('/dashboard');
        return;
      }
      this.errorMessage.set(
        code === 'incomplete_diagnostic'
          ? 'Falta responder alguna pregunta. Revísalas con "Anterior".'
          : 'No pudimos guardar tus respuestas. Inténtalo de nuevo; no se perdieron.'
      );
    } finally {
      this.submitting.set(false);
    }
  }

  /** Lleva el foco al enunciado de la nueva pregunta para que el lector de pantalla la anuncie. */
  private focusQuestion(): void {
    queueMicrotask(() => this.heading()?.nativeElement.focus());
  }
}
