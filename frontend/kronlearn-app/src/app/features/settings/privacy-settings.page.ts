import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { Router } from '@angular/router';
import {
  AiDisclosureBadgeComponent,
  BadgeComponent,
  BentoCardComponent,
  StateViewComponent,
  ThemeMode,
  ThemeService,
} from '../../design-system';
import { AuthService } from '../../core/auth/auth.service';
import { ConsentPurpose, DsarRequest, PrivacyApiService, PrivacyNotice } from '../../core/privacy/privacy.api';
import { ProfileStore } from '../profile/profile.store';
import { GamificationApi } from '../gamification/gamification.api';

@Component({
  selector: 'app-privacy-settings-page',
  standalone: true,
  imports: [BentoCardComponent, BadgeComponent, StateViewComponent, AiDisclosureBadgeComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <main class="kl-settings-grid">
      <header class="kl-settings-header">
        <div>
          <h1>Preferencias y Privacidad</h1>
          <p>KronLearn — Autonomous Adaptive Learning · Control total de apariencia y datos personales.</p>
        </div>
        <kl-ai-badge [humanReviewAvailable]="true" />
      </header>

      <kl-bento-card title="Apariencia del Ecosistema" subtitle="Dark Mode por defecto, Light Mode o preferencia del sistema.">
        <div class="kl-theme-actions" role="group" aria-label="Selector de tema visual">
          @for (opt of themeOptions; track opt.value) {
            <button
              type="button"
              class="btn"
              [class.btn-primary]="theme.mode() === opt.value"
              [class.btn-secondary]="theme.mode() !== opt.value"
              (click)="setTheme(opt.value)"
            >
              {{ opt.label }}
            </button>
          }
        </div>
      </kl-bento-card>

      <kl-bento-card title="Gamificación y ranking" subtitle="Decide si otras personas ven tu alias en el leaderboard.">
        @switch (leaderboardState()) {
          @case ('loading') {
            <kl-state-view state="loading" />
          }
          @case ('error') {
            <kl-state-view state="error" title="No pudimos cargar esta preferencia" (retry)="loadLeaderboardPreference()" />
          }
          @default {
            <label class="kl-switch">
              <input
                type="checkbox"
                role="switch"
                [checked]="showInLeaderboard()"
                [disabled]="savingLeaderboard()"
                [attr.aria-describedby]="'leaderboard-help'"
                (change)="toggleLeaderboard($any($event.target))"
              />
              <span>Mostrar mi alias en el leaderboard global y en la liga semanal</span>
            </label>
            <p id="leaderboard-help" class="kl-muted kl-help">
              Siempre apareces con un alias anónimo. Si lo desactivas, nadie más verá tu fila y tus XP no
              cuentan para las posiciones de los demás; tú sigues viendo tu progreso y tu posición estimada.
              El cambio se aplica al instante en el leaderboard global y en hasta un minuto en la liga semanal.
            </p>
            @if (leaderboardMessage()) {
              <p class="kl-status" role="status">{{ leaderboardMessage() }}</p>
            }
          }
        }
      </kl-bento-card>

      <kl-bento-card title="Transparencia y Derechos ARCO / ARCOP" subtitle="Aviso de privacidad versionado, portabilidad JSON y supresión.">
        @if (loading()) {
          <kl-state-view state="loading" />
        } @else if (errorMsg()) {
          <kl-state-view state="error" [message]="errorMsg()" (retry)="loadNotice()" />
        } @else if (notice(); as n) {
          <div class="kl-notice-meta">
            <kl-badge tone="cyan">Política v{{ n.policy_version }}</kl-badge>
            <kl-badge tone="emerald">{{ n.controller }}</kl-badge>
          </div>
          <ul class="kl-purpose-list" aria-label="Consentimientos por propósito">
            @for (p of n.purposes; track p.id) {
              <li>
                <label class="kl-switch">
                  <input
                    type="checkbox"
                    role="switch"
                    [checked]="granted().has(p.id)"
                    [disabled]="savingPurpose() === p.id"
                    [attr.aria-describedby]="'purpose-desc-' + p.id"
                    (change)="togglePurpose(p.id, $any($event.target))"
                  />
                  <span>{{ p.title }}{{ p.required ? ' (necesario para personalizar)' : '' }}</span>
                </label>
                <p [id]="'purpose-desc-' + p.id" class="kl-muted kl-help">{{ p.description }}</p>
              </li>
            }
          </ul>
          @if (consentMessage()) {
            <p class="kl-status" role="status">{{ consentMessage() }}</p>
          }
          <div class="kl-dsar-actions">
            <button type="button" class="btn btn-primary" (click)="downloadExport()">
              Exportar mis datos (JSON)
            </button>
            @if (!confirmingErase()) {
              <button type="button" class="btn btn-secondary" (click)="requestErase()">
                Solicitar supresión de cuenta
              </button>
            } @else {
              <button type="button" class="btn btn-primary" (click)="confirmErase()">
                Confirmar eliminación irreversible
              </button>
              <button type="button" class="btn btn-secondary" (click)="cancelErase()">
                Cancelar
              </button>
            }
          </div>
          @if (statusMessage()) {
            <p class="kl-status" role="status">{{ statusMessage() }}</p>
          }
          @if (dsar().length > 0) {
            <h3 class="kl-dsar-title">Tus solicitudes</h3>
            <ul class="kl-dsar-list">
              @for (r of dsar(); track r.id) {
                <li>
                  {{ r.request_type === 'export' ? 'Exportación' : 'Supresión' }} ·
                  {{ r.requested_at.slice(0, 10) }} ·
                  {{ r.status === 'completed' ? 'completada' : 'parcial (algún servicio no respondió)' }}
                </li>
              }
            </ul>
          }
        }
      </kl-bento-card>
    </main>
  `,
  styles: [`
    .kl-settings-grid {
      display: grid;
      gap: var(--space-6);
      max-width: 960px;
      margin: 0 auto;
      padding: var(--space-6);
    }
    .kl-settings-header {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: var(--space-4);
    }
    .kl-settings-header p { margin: 4px 0 0; color: var(--text-secondary); }
    .kl-theme-actions, .kl-dsar-actions, .kl-notice-meta {
      display: flex;
      flex-wrap: wrap;
      gap: var(--space-3);
      margin-top: var(--space-2);
    }
    .kl-muted { color: var(--text-muted); font-size: 0.85rem; }
    .kl-switch {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      font-weight: 600;
      color: var(--text-primary);
      cursor: pointer;
    }
    .kl-switch input {
      width: 22px;
      height: 22px;
      accent-color: var(--accent-primary-solid);
      flex-shrink: 0;
    }
    .kl-switch input:focus-visible { outline: none; box-shadow: var(--focus-ring); }
    .kl-help { margin: var(--space-2) 0 0; color: var(--text-secondary); }
    .kl-purpose-list { list-style: none; padding: 0; margin: var(--space-3) 0; display: flex; flex-direction: column; gap: var(--space-3); }
    .kl-dsar-title { margin: var(--space-4) 0 var(--space-2); font-size: var(--kl-text-base); color: var(--text-primary); }
    .kl-dsar-list { margin: 0; padding-left: var(--space-5); color: var(--text-secondary); font-size: var(--kl-text-sm); }
    .kl-status { margin-top: var(--space-3); color: var(--knowledge-cyan); font-weight: 600; }
  `],
})
export class SettingsPrivacyPage implements OnInit {
  readonly theme = inject(ThemeService);
  private readonly privacyApi = inject(PrivacyApiService);
  private readonly authService = inject(AuthService);
  private readonly router = inject(Router);
  private readonly gamificationApi = inject(GamificationApi);
  private readonly profileStore = inject(ProfileStore);

  readonly loading = signal(true);
  readonly errorMsg = signal('');
  readonly statusMessage = signal('');
  readonly confirmingErase = signal(false);
  readonly notice = signal<PrivacyNotice | null>(null);
  readonly granted = signal<ReadonlySet<ConsentPurpose>>(new Set());
  readonly savingPurpose = signal<ConsentPurpose | null>(null);
  readonly consentMessage = signal('');
  readonly dsar = signal<DsarRequest[]>([]);
  readonly leaderboardState = signal<'loading' | 'ready' | 'error'>('loading');
  readonly showInLeaderboard = signal(true);
  readonly savingLeaderboard = signal(false);
  readonly leaderboardMessage = signal('');

  readonly themeOptions: Array<{ value: ThemeMode; label: string }> = [
    { value: 'dark', label: 'Dark (Kron Midnight)' },
    { value: 'light', label: 'Light (Learning White)' },
    { value: 'system', label: 'Sistema' },
  ];

  ngOnInit(): void {
    void this.loadNotice();
    void this.loadLeaderboardPreference();
  }

  async loadLeaderboardPreference(): Promise<void> {
    this.leaderboardState.set('loading');
    try {
      const prefs = await firstValueFrom(this.gamificationApi.preferences());
      this.showInLeaderboard.set(prefs.show_in_leaderboard);
      this.leaderboardState.set('ready');
    } catch {
      this.leaderboardState.set('error');
    }
  }

  async toggleLeaderboard(input: HTMLInputElement): Promise<void> {
    const show = input.checked;
    const previous = this.showInLeaderboard();
    this.showInLeaderboard.set(show);
    this.savingLeaderboard.set(true);
    try {
      const saved = await firstValueFrom(this.gamificationApi.updatePreferences({ show_in_leaderboard: show }));
      this.showInLeaderboard.set(saved.show_in_leaderboard);
      this.leaderboardMessage.set(
        saved.show_in_leaderboard ? 'Tu alias vuelve a aparecer en el leaderboard.' : 'Ya no apareces en el leaderboard.'
      );
    } catch {
      this.showInLeaderboard.set(previous);
      // El binding [checked] no se reescribe si su valor no cambió desde el último render: se restaura a mano.
      input.checked = previous;
      this.leaderboardMessage.set('No pudimos guardar el cambio. Intenta nuevamente.');
    } finally {
      this.savingLeaderboard.set(false);
    }
  }

  setTheme(mode: ThemeMode): void {
    this.theme.setMode(mode);
  }

  async loadNotice(): Promise<void> {
    this.loading.set(true);
    this.errorMsg.set('');
    try {
      const [notice, status, dsar] = await Promise.all([
        this.privacyApi.getNotice(),
        this.privacyApi.consentStatus().catch(() => null),
        this.privacyApi.listDsar().catch(() => []),
      ]);
      this.notice.set(notice);
      this.granted.set(new Set(status?.granted ?? []));
      this.dsar.set(dsar);
    } catch {
      this.errorMsg.set('No pudimos obtener el aviso de privacidad desde el servidor.');
    } finally {
      this.loading.set(false);
    }
  }

  async downloadExport(): Promise<void> {
    this.statusMessage.set('Generando exportación portátil de tus datos...');
    try {
      const [profile, auth] = await Promise.all([
        this.privacyApi.exportProfileData(),
        this.privacyApi.exportAuthData(),
      ]);
      const blob = new Blob([JSON.stringify({ auth, profile }, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'kronlearn-personal-data.json';
      a.click();
      URL.revokeObjectURL(url);
      const missing = (profile['unavailable_services'] as string[] | undefined) ?? [];
      this.statusMessage.set(
        missing.length
          ? `Exportación descargada, pero sin datos de: ${missing.join(', ')} (no respondieron). Intenta más tarde.`
          : 'Exportación completada y descargada.'
      );
    } catch {
      this.statusMessage.set('Error al exportar datos. Verifica tu sesión activa.');
    }
  }

  requestErase(): void {
    this.confirmingErase.set(true);
    this.statusMessage.set('Esta acción anonimizará tu cuenta de forma irreversible. Confirma para continuar.');
  }

  cancelErase(): void {
    this.confirmingErase.set(false);
    this.statusMessage.set('');
  }

  async togglePurpose(purpose: ConsentPurpose, input: HTMLInputElement): Promise<void> {
    const grant = input.checked;
    const notice = this.notice();
    if (!notice) return;
    this.savingPurpose.set(purpose);
    try {
      if (grant) {
        await this.privacyApi.grantConsent(purpose, notice.policy_version);
      } else {
        await this.privacyApi.revokeConsent(purpose);
      }
      const next = new Set(this.granted());
      if (grant) next.add(purpose);
      else next.delete(purpose);
      this.granted.set(next);
      this.consentMessage.set(
        grant ? 'Consentimiento registrado.' : 'Consentimiento retirado. Se aplica en todos los servicios en menos de un minuto.'
      );
    } catch {
      input.checked = !grant;
      this.consentMessage.set('No pudimos guardar el cambio. Intenta nuevamente.');
    } finally {
      this.savingPurpose.set(null);
    }
  }

  async confirmErase(): Promise<void> {
    this.confirmingErase.set(false);
    this.statusMessage.set('Procesando solicitud de supresión de cuenta...');
    try {
      await this.privacyApi.eraseMyAccount();
      this.statusMessage.set('Cuenta y perfil marcados para supresión conforme a ARCO/ARCOP.');
      this.profileStore.clear();
      this.authService.clearSession();
      void this.router.navigateByUrl('/login');
    } catch {
      this.statusMessage.set('No se pudo completar la supresión. Intenta nuevamente.');
    }
  }
}
