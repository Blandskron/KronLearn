import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { ConsentPurpose, PrivacyApiService, PrivacyNotice } from '../../../core/privacy/privacy.api';
import { KlAuthLayoutComponent, KlFormFieldComponent, StateViewComponent } from '../../../design-system';
import { KnowledgeLevel, Pace } from '../models';
import { ProfileApi, profileErrorCode } from '../profile.api';
import { ProfileStore } from '../profile.store';

const ERROR_MESSAGES: Record<string, string> = {
  minimum_age: 'KronLearn está disponible desde los 14 años. Si eres menor, pide a un adulto que te acompañe.',
  consent_required: 'Necesitamos tu consentimiento de perfilamiento para crear tu ruta.',
  rate_limited: 'Hiciste varios intentos seguidos. Espera unos minutos y vuelve a intentarlo.',
  unavailable: 'El servicio no respondió. Tus datos no se perdieron: inténtalo de nuevo.',
  policy_outdated: 'El aviso de privacidad cambió. Revísalo y vuelve a confirmar.',
};

@Component({
  standalone: true,
  selector: 'app-profile-init',
  imports: [ReactiveFormsModule, KlAuthLayoutComponent, KlFormFieldComponent, StateViewComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './init.page.html',
  styleUrls: ['./init.page.css'],
})
export class InitPage implements OnInit {
  private readonly fb = inject(NonNullableFormBuilder);
  private readonly api = inject(ProfileApi);
  private readonly privacy = inject(PrivacyApiService);
  private readonly store = inject(ProfileStore);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  readonly notice = signal<PrivacyNotice | null>(null);
  readonly noticeState = signal<'loading' | 'ready' | 'error'>('loading');
  readonly submitting = signal(false);
  readonly errorMessage = signal('');
  /** El perfil ya estaba diagnosticado: se pide confirmar el reinicio (se pierde el diagnóstico). */
  readonly confirmRestart = signal(false);
  readonly restartRequested = signal(false);

  readonly optionalPurposes = computed(() => this.notice()?.purposes.filter((p) => !p.required) ?? []);
  readonly requiredPurpose = computed(() => this.notice()?.purposes.find((p) => p.required) ?? null);

  readonly countries = [
    'Argentina', 'Bolivia', 'Brasil', 'Chile', 'Colombia', 'Costa Rica', 'Cuba', 'Ecuador', 'El Salvador',
    'España', 'Guatemala', 'Honduras', 'México', 'Nicaragua', 'Panamá', 'Paraguay', 'Perú', 'Puerto Rico',
    'República Dominicana', 'Uruguay', 'Venezuela', 'Otro',
  ];
  readonly languages = [
    { code: 'es', label: 'Español' },
    { code: 'en', label: 'English' },
    { code: 'pt', label: 'Português' },
  ];
  readonly levels: { value: KnowledgeLevel; label: string }[] = [
    { value: 'none', label: 'Sin conocimientos previos' },
    { value: 'beginner', label: 'Principiante' },
    { value: 'intermediate', label: 'Intermedio' },
    { value: 'advanced', label: 'Avanzado' },
  ];
  readonly paces: { value: Pace; label: string }[] = [
    { value: 'relaxed', label: 'Tranquilo (unos 15 minutos por sesión)' },
    { value: 'moderate', label: 'Moderado (unos 25 minutos)' },
    { value: 'intensive', label: 'Intensivo (40 minutos o más)' },
  ];

  readonly form = this.fb.group({
    target_topic: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(255)]],
    learning_goal: ['', [Validators.maxLength(200)]],
    prior_knowledge_level: this.fb.control<KnowledgeLevel>('beginner'),
    pace: this.fb.control<Pace>('moderate'),
    language: ['es'],
    age: this.fb.control<number | null>(null, [Validators.required, Validators.min(5), Validators.max(120)]),
    country: [''],
    consent_profiling: [false, [Validators.requiredTrue]],
    consent_ai_external_processing: [false],
    consent_affective_coaching: [false],
  });

  ngOnInit(): void {
    this.restartRequested.set(this.route.snapshot.queryParamMap.get('restart') === 'true');
    void this.loadNotice();
  }

  async loadNotice(): Promise<void> {
    this.noticeState.set('loading');
    try {
      this.notice.set(await this.privacy.getNotice());
      this.noticeState.set('ready');
    } catch {
      this.noticeState.set('error');
    }
  }

  fieldError(name: 'target_topic' | 'learning_goal' | 'age'): string | null {
    const control = this.form.controls[name];
    if (!control.touched || control.valid) return null;
    if (control.hasError('required')) {
      return name === 'age' ? 'Indica tu edad.' : 'Indica qué quieres aprender.';
    }
    if (control.hasError('minlength')) return 'Escribe al menos 2 caracteres.';
    if (control.hasError('maxlength')) return 'El texto es demasiado largo.';
    if (control.hasError('min') || control.hasError('max')) return 'Ingresa una edad válida.';
    return null;
  }

  consentError(): string | null {
    const control = this.form.controls.consent_profiling;
    return control.touched && control.invalid ? 'Este consentimiento es necesario para crear tu perfil.' : null;
  }

  async submit(restart = this.restartRequested()): Promise<void> {
    if (this.form.invalid || !this.notice()) {
      this.form.markAllAsTouched();
      this.focusFirstInvalid();
      return;
    }
    this.submitting.set(true);
    this.errorMessage.set('');
    const value = this.form.getRawValue();
    try {
      await this.grantConsents(value);
      const res = await firstValueFrom(
        this.api.init(
          {
            target_topic: value.target_topic.trim(),
            learning_goals: value.learning_goal.trim() ? [value.learning_goal.trim()] : undefined,
            prior_knowledge_level: value.prior_knowledge_level,
            pace: value.pace,
            language: value.language,
            age: Number(value.age),
            country: value.country || undefined,
          },
          restart
        )
      );
      this.store.set(res.learner_profile);
      await this.router.navigateByUrl('/profile/detect');
    } catch (err) {
      const code = profileErrorCode(err) ?? this.consentErrorCode(err);
      if (code === 'profile_exists') {
        this.confirmRestart.set(true);
      } else {
        if (code === 'policy_outdated') void this.loadNotice();
        this.errorMessage.set(ERROR_MESSAGES[code ?? ''] ?? 'No pudimos crear tu perfil. Inténtalo de nuevo.');
      }
    } finally {
      this.submitting.set(false);
    }
  }

  confirmAndRestart(): void {
    this.confirmRestart.set(false);
    void this.submit(true);
  }

  private async grantConsents(value: {
    consent_ai_external_processing: boolean;
    consent_affective_coaching: boolean;
  }): Promise<void> {
    const version = this.notice()!.policy_version;
    const purposes: ConsentPurpose[] = ['educational_profiling'];
    if (value.consent_ai_external_processing) purposes.push('ai_external_processing');
    if (value.consent_affective_coaching) purposes.push('affective_coaching');
    for (const purpose of purposes) {
      await this.privacy.grantConsent(purpose, version);
    }
  }

  private consentErrorCode(err: unknown): string | null {
    const detail = (err as { error?: { detail?: { code?: string } } })?.error?.detail;
    return detail?.code ?? null;
  }

  private focusFirstInvalid(): void {
    if (typeof document === 'undefined') return;
    const first = document.querySelector<HTMLElement>('form .ng-invalid:not(form)');
    first?.focus();
  }
}
