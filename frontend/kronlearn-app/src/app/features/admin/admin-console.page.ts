import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { LucideAngularModule, ShieldAlert, Activity, Award, GitBranch, CheckCircle2 } from 'lucide-angular';
import { AiDisclosureBadgeComponent, BadgeComponent, BentoCardComponent, StateViewComponent } from '../../design-system';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { CertificatesApi } from '../certificates/certificates.api';
import { CurriculumApi } from '../curriculum/curriculum.api';
import { AppealRecordOut, EvaluationApi } from '../evaluation/evaluation.api';
import { ToastService } from '../../shared/services/toast.service';
import { CourseAuthoringStudioComponent } from './course-authoring-studio.component';

interface AiTransparencyInfo {
  ai_generated: boolean;
  disclosure: string;
  human_review_available: boolean;
}

interface ServiceHealthStatus {
  name: string;
  url: string;
  status: 'unknown' | 'online' | 'offline';
}

@Component({
  selector: 'app-admin-console-page',
  standalone: true,
  imports: [
    FormsModule,
    RouterLink,
    LucideAngularModule,
    AiDisclosureBadgeComponent,
    BadgeComponent,
    BentoCardComponent,
    StateViewComponent,
    CourseAuthoringStudioComponent,
  ],
  providers: [],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="kl-admin-wrap" aria-labelledby="admin-title">
      <header class="kl-admin-header">
        <div>
          <h1 id="admin-title">Consola de Administración</h1>
          <p class="kl-admin-sub">
            Gobernanza curricular, supervisión de transparencia IA (EU AI Act) y salud de microservicios.
          </p>
        </div>
        <kl-ai-badge />
      </header>

      <div class="kl-admin-grid">
        <!-- Gobernanza Curricular -->
        <kl-bento-card
          title="Gobernanza Curricular"
          subtitle="Aprobación de niveles y generación de rutas"
          [glass]="true"
        >
          <div class="kl-admin-links">
            <a routerLink="/curriculum/generate-route" class="kl-btn kl-btn--ghost">
              <lucide-icon [img]="GitBranchIcon" [size]="16" />
              <span>Generar Ruta</span>
            </a>
            <a routerLink="/curriculum/approve-level" class="kl-btn kl-btn--ghost">
              <lucide-icon [img]="CheckCircle2Icon" [size]="16" />
              <span>Flujo de Aprobación</span>
            </a>
            <a routerLink="/certificates/issue" class="kl-btn kl-btn--ghost">
              <lucide-icon [img]="AwardIcon" [size]="16" />
              <span>Emitir Certificado</span>
            </a>
          </div>

          <form class="kl-admin-form" (ngSubmit)="submitLevelDecision()">
            <label for="level-id">ID del nivel a dictaminar</label>
            <input
              id="level-id"
              name="levelId"
              [(ngModel)]="levelId"
              placeholder="Ej: 42 o UUID de nivel"
              required
            />
            <label for="level-user-ref">Referencia del estudiante</label>
            <input
              id="level-user-ref"
              name="levelUserRef"
              [(ngModel)]="levelUserRef"
              placeholder="Ej: user-55 o UUID del estudiante"
              required
            />
            <label for="level-decision">Decisión</label>
            <select id="level-decision" name="decision" [(ngModel)]="decision">
              <option value="approved">Aprobar nivel</option>
              <option value="needs_revision">Solicitar revisión</option>
              <option value="rejected">Rechazar nivel</option>
            </select>
            <label for="level-reviewer-note">Nota del revisor (opcional)</label>
            <input
              id="level-reviewer-note"
              name="reviewerNote"
              [(ngModel)]="reviewerNote"
              placeholder="Observaciones pedagógicas..."
            />
            <button
              type="submit"
              class="kl-btn kl-btn--primary"
              [disabled]="submittingDecision() || !levelId.trim() || !levelUserRef.trim()"
            >
              @if (submittingDecision()) {
                <span>Aplicando…</span>
              } @else {
                <span>Registrar dictamen</span>
              }
            </button>
          </form>
        </kl-bento-card>

        <!-- Autoría de Práctica Rápida -->
        <kl-bento-card
          title="Crear Práctica Rápida"
          subtitle="Publica ejercicios de opción múltiple en el banco activo de entrenamiento"
          [glass]="true"
        >
          <form class="kl-admin-form" (ngSubmit)="submitQuickTraining()">
            <label for="qt-topic">Temática</label>
            <input id="qt-topic" name="qtTopic" [(ngModel)]="qtTopic" placeholder="Ej: Inteligencia Artificial" required />

            <label for="qt-title">Título</label>
            <input id="qt-title" name="qtTitle" [(ngModel)]="qtTitle" placeholder="Ej: Regresión Logística" required />

            <label for="qt-question">Pregunta</label>
            <input id="qt-question" name="qtQuestion" [(ngModel)]="qtQuestion" placeholder="Enunciado del ejercicio..." required />

            <label for="qt-a">Opción A</label>
            <input id="qt-a" name="qtOptionA" [(ngModel)]="qtOptionA" required />

            <label for="qt-b">Opción B</label>
            <input id="qt-b" name="qtOptionB" [(ngModel)]="qtOptionB" required />

            <label for="qt-c">Opción C</label>
            <input id="qt-c" name="qtOptionC" [(ngModel)]="qtOptionC" required />

            <label for="qt-d">Opción D</label>
            <input id="qt-d" name="qtOptionD" [(ngModel)]="qtOptionD" required />

            <label for="qt-correct">Opción correcta</label>
            <select id="qt-correct" name="qtCorrect" [(ngModel)]="qtCorrect">
              <option value="A">A</option>
              <option value="B">B</option>
              <option value="C">C</option>
              <option value="D">D</option>
            </select>

            <button
              type="submit"
              class="kl-btn kl-btn--primary"
              [disabled]="creatingTraining() || !qtTitle.trim() || !qtQuestion.trim() || !qtOptionA.trim() || !qtOptionB.trim() || !qtOptionC.trim() || !qtOptionD.trim()"
            >
              @if (creatingTraining()) {
                <span>Publicando…</span>
              } @else {
                <span>Publicar ejercicio</span>
              }
            </button>
          </form>
        </kl-bento-card>

        <!-- Supervisión de IA -->
        <kl-bento-card
          title="Supervisión y Transparencia IA"
          subtitle="Contrato real de cumplimiento EU AI Act Art. 50 / GDPR Art. 22"
          [glass]="true"
        >
          <div class="kl-admin-actions">
            <button type="button" class="kl-btn kl-btn--primary" (click)="loadAiTransparency()" [disabled]="loadingAi()">
              <lucide-icon [img]="ShieldAlertIcon" [size]="16" />
              <span>Consultar política IA</span>
            </button>
          </div>

          @if (loadingAi()) {
            <kl-state-view state="loading" />
          } @else if (aiError()) {
            <kl-state-view state="error" [message]="aiError()!" (retry)="loadAiTransparency()" />
          } @else if (aiInfo(); as info) {
            <dl class="kl-admin-dl">
              <div>
                <dt>Divulgación</dt>
                <dd>{{ info.disclosure }}</dd>
              </div>
              <div>
                <dt>Estado IA</dt>
                <dd><kl-badge tone="indigo">{{ info.ai_generated ? 'Evaluación asistida por IA' : 'Estándar' }}</kl-badge></dd>
              </div>
              <div>
                <dt>Revisión humana</dt>
                <dd>{{ info.human_review_available ? 'Habilitada (GDPR Art. 22)' : 'No disponible' }}</dd>
              </div>
            </dl>
          } @else {
            <kl-state-view
              state="empty"
              message="Presiona 'Consultar política IA' para verificar el estado real desde evaluation-service."
            />
          }
        </kl-bento-card>

        <!-- Cola de Apelaciones Humanas (GDPR Art. 22) -->
        <kl-bento-card
          title="Apelaciones de Revisión Humana"
          subtitle="Gestiona solicitudes de revisión humana sobre evaluaciones (GDPR Art. 22)"
          [glass]="true"
        >
          <div class="kl-admin-actions">
            <button type="button" class="kl-btn kl-btn--primary" (click)="loadPendingAppeals()" [disabled]="loadingAppeals()">
              <span>Cargar apelaciones</span>
            </button>
          </div>

          @if (loadingAppeals()) {
            <kl-state-view state="loading" />
          } @else if (appeals().length === 0) {
            <kl-state-view
              state="empty"
              message="Sin apelaciones pendientes cargadas."
            />
          } @else {
            <ul class="kl-health-list">
              @for (ap of appeals(); track ap.id) {
                <li class="kl-health-item">
                  <div>
                    <strong>{{ ap.evaluation_id }}</strong> · <span>{{ ap.reason }}</span>
                  </div>
                  <div class="kl-admin-actions">
                    <kl-badge [tone]="ap.status === 'resolved' || ap.status === 'approved' ? 'emerald' : 'gold'">
                      {{ ap.status }}
                    </kl-badge>
                    @if (ap.status === 'queued_for_human_review') {
                      <button
                        type="button"
                        class="kl-btn kl-btn--ghost"
                        (click)="resolveHumanAppeal(ap.id)"
                      >
                        Resolver
                      </button>
                    }
                  </div>
                </li>
              }
            </ul>
          }
        </kl-bento-card>

        <!-- Salud Real de Microservicios -->
        <kl-bento-card
          title="Estado de Microservicios"
          subtitle="Verificación en vivo contra /health de los servicios configurados"
          [glass]="true"
        >
          <div class="kl-admin-actions">
            <button type="button" class="kl-btn kl-btn--primary" (click)="checkServicesHealth()" [disabled]="checkingHealth()">
              <lucide-icon [img]="ActivityIcon" [size]="16" />
              <span>Verificar servicios</span>
            </button>
          </div>

          <ul class="kl-health-list">
            @for (svc of servicesHealth(); track svc.name) {
              <li class="kl-health-item">
                <div>
                  <strong>{{ svc.name }}</strong>
                  <div class="kl-health-url"><code>{{ svc.url }}</code></div>
                </div>
                @if (svc.status === 'online') {
                  <kl-badge tone="emerald">Online</kl-badge>
                } @else if (svc.status === 'offline') {
                  <kl-badge tone="gold">Sin respuesta</kl-badge>
                } @else {
                  <kl-badge tone="neutral">Sin verificar</kl-badge>
                }
              </li>
            }
          </ul>
        </kl-bento-card>

        <!-- Gestión y Revocación de Certificados -->
        <kl-bento-card
          title="Revocación de Certificados"
          subtitle="Anulación trazable de credenciales emitidas por código único"
          [glass]="true"
        >
          <form class="kl-admin-form" (ngSubmit)="submitCertificateRevocation()">
            <label for="revoke-cert-code">Código de certificado</label>
            <input
              id="revoke-cert-code"
              name="revokeCode"
              [(ngModel)]="revokeCode"
              placeholder="Ej: CERT-2026-AB12CD34EF12"
              required
            />
            <label for="revoke-cert-reason">Motivo de revocación (mín. 5 caracteres)</label>
            <input
              id="revoke-cert-reason"
              name="revokeReason"
              [(ngModel)]="revokeReason"
              placeholder="Ej: Emisión duplicada o fraude verificado"
              minlength="5"
              required
            />
            <button
              type="submit"
              class="kl-btn kl-btn--primary"
              [disabled]="revokingCert() || !revokeCode.trim() || revokeReason.trim().length < 5"
            >
              @if (revokingCert()) {
                <span>Revocando…</span>
              } @else {
                <span>Revocar certificado</span>
              }
            </button>
          </form>
        </kl-bento-card>

        <kl-course-authoring-studio />
      </div>
    </section>
  `,
  styles: [`
    .kl-admin-wrap {
      max-width: 1200px;
      margin: 0 auto;
      padding: var(--space-6, 24px);
      display: grid;
      gap: var(--space-6, 24px);
    }
    .kl-admin-header {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: var(--space-4, 16px);
    }
    .kl-admin-sub {
      margin: 0;
      color: var(--text-secondary);
    }
    .kl-admin-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: var(--space-6, 24px);
    }
    .kl-admin-links,
    .kl-admin-actions {
      display: flex;
      flex-wrap: wrap;
      gap: var(--space-2, 8px);
      margin-bottom: var(--space-4, 16px);
    }
    .kl-admin-form {
      display: grid;
      gap: var(--space-2, 8px);
    }
    .kl-admin-form label {
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--text-secondary);
    }
    .kl-admin-form input,
    .kl-admin-form select {
      padding: var(--space-3, 12px);
      border-radius: var(--radius-md, 12px);
      border: 1px solid var(--border-subtle);
      background: var(--bg-canvas);
      color: var(--text-primary);
    }
    .kl-admin-dl {
      display: grid;
      gap: var(--space-3, 12px);
      margin: 0;
    }
    .kl-admin-dl dt {
      font-size: 0.8rem;
      color: var(--text-muted);
      font-weight: 600;
    }
    .kl-admin-dl dd {
      margin: 0.2rem 0 0;
      color: var(--text-primary);
    }
    .kl-health-list {
      list-style: none;
      margin: 0;
      padding: 0;
      display: grid;
      gap: var(--space-2, 8px);
    }
    .kl-health-item {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: var(--space-3, 12px);
      padding: var(--space-3, 12px);
      border-radius: var(--radius-md, 12px);
      border: 1px solid var(--border-subtle);
      background: var(--bg-surface-elevated);
    }
    .kl-health-url {
      font-size: 0.78rem;
      color: var(--text-muted);
    }
    .kl-btn {
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      padding: 0.55rem 0.9rem;
      border-radius: var(--radius-md, 12px);
      font-size: 0.85rem;
      font-weight: 600;
      text-decoration: none;
      border: 1px solid transparent;
      cursor: pointer;
    }
    .kl-btn--primary {
      background: var(--kron-indigo);
      color: #ffffff;
    }
    .kl-btn--ghost {
      background: transparent;
      border-color: var(--border-subtle);
      color: var(--text-primary);
    }
  `],
})
export class AdminConsolePage {
  readonly ShieldAlertIcon = ShieldAlert;
  readonly ActivityIcon = Activity;
  readonly AwardIcon = Award;
  readonly GitBranchIcon = GitBranch;
  readonly CheckCircle2Icon = CheckCircle2;

  private readonly http = inject(HttpClient);
  private readonly services = inject(ENV_SERVICES);
  private readonly curriculumApi = inject(CurriculumApi);
  private readonly evaluationApi = inject(EvaluationApi);
  private readonly toast = inject(ToastService);

  private readonly certificatesApi = inject(CertificatesApi);

  levelId = '';
  levelUserRef = '';
  reviewerNote = '';
  decision: 'approved' | 'rejected' | 'needs_revision' = 'approved';
  submittingDecision = signal(false);

  qtTopic = 'General';
  qtTitle = '';
  qtQuestion = '';
  qtOptionA = '';
  qtOptionB = '';
  qtOptionC = '';
  qtOptionD = '';
  qtCorrect: 'A' | 'B' | 'C' | 'D' = 'A';
  creatingTraining = signal(false);

  revokeCode = '';
  revokeReason = '';
  revokingCert = signal(false);

  loadingAi = signal(false);
  aiError = signal<string | null>(null);
  aiInfo = signal<AiTransparencyInfo | null>(null);

  loadingAppeals = signal(false);
  appeals = signal<AppealRecordOut[]>([]);

  checkingHealth = signal(false);
  servicesHealth = signal<ServiceHealthStatus[]>([
    { name: 'Auth Service', url: this.services.auth, status: 'unknown' },
    { name: 'Curriculum Service', url: this.services.curriculum, status: 'unknown' },
    { name: 'Evaluation Service', url: this.services.evaluation, status: 'unknown' },
    { name: 'Certificates Service', url: this.services.certificates, status: 'unknown' },
  ]);

  async submitLevelDecision(): Promise<void> {
    const id = this.levelId.trim();
    const userRef = this.levelUserRef.trim();
    if (!id || !userRef) return;
    this.submittingDecision.set(true);
    try {
      await firstValueFrom(
        this.curriculumApi.approveLevel(id, {
          user_ref: userRef,
          decision: this.decision,
          reviewer_note: this.reviewerNote.trim() || null,
        })
      );
      this.toast.success(`Dictamen "${this.decision}" registrado para el nivel ${id}.`);
      this.levelId = '';
      this.levelUserRef = '';
      this.reviewerNote = '';
    } catch {
      this.toast.error('No se pudo registrar el dictamen curricular.');
    } finally {
      this.submittingDecision.set(false);
    }
  }

  async submitQuickTraining(): Promise<void> {
    if (!this.qtTitle.trim() || !this.qtQuestion.trim() || this.creatingTraining()) return;
    this.creatingTraining.set(true);
    try {
      await firstValueFrom(
        this.curriculumApi.createTraining({
          topic: this.qtTopic.trim() || 'General',
          title: this.qtTitle.trim(),
          question: this.qtQuestion.trim(),
          option_a: this.qtOptionA.trim(),
          option_b: this.qtOptionB.trim(),
          option_c: this.qtOptionC.trim(),
          option_d: this.qtOptionD.trim(),
          correct_option: this.qtCorrect,
        })
      );
      this.toast.success(`Práctica "${this.qtTitle.trim()}" publicada en el banco activo.`);
      this.qtTitle = '';
      this.qtQuestion = '';
      this.qtOptionA = '';
      this.qtOptionB = '';
      this.qtOptionC = '';
      this.qtOptionD = '';
      this.qtCorrect = 'A';
    } catch {
      this.toast.error('No se pudo publicar la práctica rápida.');
    } finally {
      this.creatingTraining.set(false);
    }
  }

  async loadAiTransparency(): Promise<void> {
    this.loadingAi.set(true);
    this.aiError.set(null);
    try {
      const res = await firstValueFrom(this.evaluationApi.getAiTransparency());
      this.aiInfo.set(res);
    } catch {
      this.aiError.set('No se pudo consultar la política de transparencia IA en este momento.');
    } finally {
      this.loadingAi.set(false);
    }
  }

  async loadPendingAppeals(): Promise<void> {
    this.loadingAppeals.set(true);
    try {
      const items = await firstValueFrom(this.evaluationApi.getAppeals({ limit: 20, offset: 0 }));
      this.appeals.set(items);
    } catch {
      this.toast.error('No se pudieron cargar las apelaciones humanas.');
    } finally {
      this.loadingAppeals.set(false);
    }
  }

  async resolveHumanAppeal(appealId: string): Promise<void> {
    try {
      const updated = await firstValueFrom(
        this.evaluationApi.resolveAppeal(appealId, {
          status: 'resolved',
          resolution_note: 'Revisado y resuelto desde consola administrativa.',
        })
      );
      this.appeals.update((list) => list.map((a) => (a.id === appealId ? updated : a)));
      this.toast.success('Apelación marcada como resuelta.');
    } catch {
      this.toast.error('No se pudo resolver la apelación.');
    }
  }

  async submitCertificateRevocation(): Promise<void> {
    const code = this.revokeCode.trim();
    const reason = this.revokeReason.trim();
    if (!code || reason.length < 5) return;
    this.revokingCert.set(true);
    try {
      await firstValueFrom(this.certificatesApi.revoke(code, reason));
      this.toast.success(`Certificado ${code} revocado con trazabilidad.`);
      this.revokeCode = '';
      this.revokeReason = '';
    } catch (err) {
      const httpErr = err as HttpErrorResponse;
      if (httpErr?.status === 409) {
        this.toast.info(`El certificado ${code} ya se encontraba revocado.`);
      } else if (httpErr?.status === 404) {
        this.toast.error(`No se encontró el certificado ${code}.`);
      } else {
        this.toast.error('No se pudo revocar el certificado.');
      }
    } finally {
      this.revokingCert.set(false);
    }
  }

  async checkServicesHealth(): Promise<void> {
    this.checkingHealth.set(true);
    const current = this.servicesHealth();
    const updated = await Promise.all(
      current.map(async (svc): Promise<ServiceHealthStatus> => {
        try {
          await firstValueFrom(this.http.get(`${svc.url}/health`));
          return { ...svc, status: 'online' };
        } catch {
          return { ...svc, status: 'offline' };
        }
      })
    );
    this.servicesHealth.set(updated);
    this.checkingHealth.set(false);
  }
}
