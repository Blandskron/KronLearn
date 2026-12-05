import { Injectable, computed, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ProfileApi } from './profile.api';
import { FeedbackResponse, LearnerProfile } from './models';

export type ProfileLoadState = 'idle' | 'loading' | 'missing' | 'ready' | 'error';

/** Claves que versiones anteriores guardaban en localStorage con datos del perfil. */
const LEGACY_KEYS = ['profile', 'scenarios', 'feedback', 'perfil_segmento'];

/**
 * Estado del perfil del estudiante, única fuente de la regla "perfil completo" (status === 'diagnosed').
 * Vive en memoria: no guarda datos personales en el navegador.
 */
@Injectable({ providedIn: 'root' })
export class ProfileStore {
  private readonly api = inject(ProfileApi);

  private readonly _profile = signal<LearnerProfile | null>(null);
  private readonly _state = signal<ProfileLoadState>('idle');
  private readonly _feedback = signal<FeedbackResponse | null>(null);

  readonly profile = this._profile.asReadonly();
  readonly state = this._state.asReadonly();
  /** Resultado del último diagnóstico (para la pantalla de cierre del onboarding). */
  readonly feedback = this._feedback.asReadonly();
  readonly isDiagnosed = computed(() => this._profile()?.status === 'diagnosed');
  readonly needsDiagnostic = computed(() => this._profile()?.status === 'draft');

  constructor() {
    if (typeof localStorage !== 'undefined') {
      for (const key of LEGACY_KEYS) localStorage.removeItem(key);
    }
  }

  /** Carga el perfil; `missing` si el estudiante aún no lo crea (404). */
  async load(force = false): Promise<ProfileLoadState> {
    if (!force && (this._state() === 'ready' || this._state() === 'missing')) return this._state();
    this._state.set('loading');
    try {
      this._profile.set(await firstValueFrom(this.api.getMyProfile()));
      this._state.set('ready');
    } catch (err) {
      this._profile.set(null);
      this._state.set(err instanceof HttpErrorResponse && err.status === 404 ? 'missing' : 'error');
    }
    return this._state();
  }

  /** Ruta que corresponde al estado del onboarding (null si el perfil está completo). */
  async pendingRoute(): Promise<string | null> {
    const state = await this.load();
    if (state === 'missing') return '/profile/init';
    if (state === 'ready' && this.needsDiagnostic()) return '/profile/detect';
    return null;
  }

  set(profile: LearnerProfile): void {
    this._profile.set(profile);
    this._state.set('ready');
  }

  setFeedback(feedback: FeedbackResponse): void {
    this._feedback.set(feedback);
    this.set(feedback.learner_profile);
  }

  clear(): void {
    this._profile.set(null);
    this._feedback.set(null);
    this._state.set('idle');
  }
}
