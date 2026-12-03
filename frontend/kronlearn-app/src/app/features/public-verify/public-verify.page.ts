import { DatePipe, isPlatformBrowser } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, OnInit, PLATFORM_ID, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { BadgeComponent, BentoCardComponent, StateViewComponent } from '../../design-system';
import { CertificatesApi } from '../certificates/certificates.api';
import { CertificateIntegrityResponse, CertificatePublic } from '../certificates/models';

@Component({
  selector: 'app-public-verify-page',
  standalone: true,
  imports: [DatePipe, FormsModule, BentoCardComponent, BadgeComponent, StateViewComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <main class="kl-verify-wrap">
      <h1 class="sr-only">Verificación Pública de Certificados</h1>
      <kl-bento-card
        title="Verificación Pública de Certificados"
        subtitle="KronLearn — Autonomous Adaptive Learning · Valida la autenticidad, integridad criptográfica y credencial W3C VC 2.0."
        [glass]="true"
      >
        <form class="kl-verify-form" (ngSubmit)="verify()">
          <label for="cert-code" class="sr-only">Código de certificado</label>
          <input
            id="cert-code"
            name="code"
            type="text"
            [(ngModel)]="code"
            placeholder="Ej: CERT-2026-AB12CD34EF12"
            required
          />
          <button type="submit" class="btn btn-primary" [disabled]="loading()">
            {{ loading() ? 'Verificando...' : 'Verificar' }}
          </button>
        </form>

        @if (loading()) {
          <kl-state-view state="loading" />
        } @else if (errorMsg()) {
          <kl-state-view state="error" [message]="errorMsg()" (retry)="verify()" />
        } @else if (result(); as res) {
          <div class="kl-verify-result" role="status" aria-live="polite">
            <div class="kl-verify-badges">
              @if (res.valid) {
                <kl-badge tone="emerald">Certificado Válido</kl-badge>
              } @else if (res.status === 'revoked') {
                <kl-badge tone="danger">Certificado Revocado</kl-badge>
              } @else if (res.status === 'redacted') {
                <kl-badge tone="neutral">Titular Anonimizado (GDPR)</kl-badge>
              } @else if (res.status === 'expired') {
                <kl-badge tone="gold">Certificado Expirado</kl-badge>
              } @else {
                <kl-badge tone="danger">Certificado No Válido</kl-badge>
              }

              @if (integrity(); as integ) {
                <kl-badge [tone]="integ.snapshot_verified ? 'cyan' : 'danger'">
                  {{ integ.snapshot_verified ? 'Integridad SHA-256 Verificada' : 'Integridad No Verificada' }}
                </kl-badge>
                @if (integ.signature_verified) {
                  <kl-badge tone="indigo">Firma HMAC Verificada</kl-badge>
                }
              }
            </div>

            <dl class="kl-verify-meta">
              <div>
                <dt>Titular</dt>
                <dd>{{ res.student_name }}</dd>
              </div>
              <div>
                <dt>Curso</dt>
                <dd>{{ res.course_name }}</dd>
              </div>
              <div>
                <dt>Código</dt>
                <dd><code>{{ res.certificate_code }}</code></dd>
              </div>
              @if (res.discipline) {
                <div>
                  <dt>Disciplina</dt>
                  <dd>{{ res.discipline }}</dd>
                </div>
              }
              <div>
                <dt>Emisión</dt>
                <dd>{{ res.issued_at | date: 'mediumDate' }}</dd>
              </div>
              @if (res.revoked_at) {
                <div>
                  <dt>Revocado el</dt>
                  <dd>{{ res.revoked_at | date: 'medium' }}</dd>
                </div>
              }
              @if (res.revocation_reason) {
                <div>
                  <dt>Motivo</dt>
                  <dd>{{ res.revocation_reason }}</dd>
                </div>
              }
            </dl>

            <div class="kl-verify-options">
              <label for="pdf-lang">Idioma PDF</label>
              <select id="pdf-lang" name="pdfLang" [(ngModel)]="pdfLang">
                <option value="es">Español (ES)</option>
                <option value="en">English (EN)</option>
              </select>
              <label for="pdf-theme">Tema PDF</label>
              <select id="pdf-theme" name="pdfTheme" [(ngModel)]="pdfTheme">
                <option value="light">Claro</option>
                <option value="dark">Oscuro</option>
              </select>
            </div>

            <div class="kl-verify-actions">
              <button type="button" class="btn btn-primary" [disabled]="downloadingPdf()" (click)="downloadPdf()">
                {{ downloadingPdf() ? 'Generando PDF...' : 'Descargar PDF' }}
              </button>
              <button type="button" class="btn btn-secondary" [disabled]="downloadingVc()" (click)="downloadW3cVc()">
                {{ downloadingVc() ? 'Exportando...' : 'Descargar W3C VC (JSON)' }}
              </button>
              <button type="button" class="btn btn-secondary" (click)="copyVerifyLink()">
                Copiar enlace
              </button>
            </div>

            @if (actionFeedback()) {
              <p class="kl-action-feedback" role="status">{{ actionFeedback() }}</p>
            }
          </div>
        }
      </kl-bento-card>
    </main>
  `,
  styles: [`
    .kl-verify-wrap {
      max-width: 720px;
      margin: var(--space-10, 2.5rem) auto;
      padding: var(--space-4);
    }
    .kl-verify-form {
      display: flex;
      gap: var(--space-3);
      flex-wrap: wrap;
    }
    .kl-verify-form input {
      flex: 1;
      min-width: 220px;
      padding: var(--space-3) var(--space-4);
      border-radius: var(--radius-md);
      border: 1px solid var(--border-subtle);
      background: var(--bg-canvas);
      color: var(--text-primary);
      font-family: var(--font-mono);
    }
    .kl-verify-result {
      margin-top: var(--space-6);
      display: grid;
      gap: var(--space-4);
    }
    .kl-verify-badges,
    .kl-verify-actions,
    .kl-verify-options {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: var(--space-2);
    }
    .kl-verify-options label {
      font-size: 0.85rem;
      color: var(--text-secondary);
      font-weight: 600;
    }
    .kl-verify-options select {
      padding: 0.4rem 0.65rem;
      border-radius: var(--radius-sm);
      border: 1px solid var(--border-subtle);
      background: var(--bg-surface-elevated);
      color: var(--text-primary);
    }
    .kl-verify-meta {
      margin: 0;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: var(--space-3);
    }
    .kl-verify-meta dt {
      font-size: 0.8rem;
      color: var(--text-muted);
      font-weight: 600;
    }
    .kl-verify-meta dd {
      margin: 0.2rem 0 0;
      color: var(--text-primary);
      overflow-wrap: anywhere;
    }
    .kl-action-feedback {
      margin: 0;
      font-size: 0.88rem;
      font-weight: 600;
      color: var(--knowledge-cyan);
    }
    .sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
    }
    @media print {
      .kl-verify-form,
      .kl-verify-options,
      .kl-verify-actions {
        display: none !important;
      }
      .kl-verify-wrap {
        margin: 0;
        max-width: 100%;
      }
    }
  `],
})
export class PublicVerifyPage implements OnInit {
  private readonly api = inject(CertificatesApi);
  private readonly route = inject(ActivatedRoute);
  private readonly platformId = inject(PLATFORM_ID);

  code = '';
  pdfLang: 'es' | 'en' = 'es';
  pdfTheme: 'light' | 'dark' = 'light';

  readonly loading = signal(false);
  readonly downloadingPdf = signal(false);
  readonly downloadingVc = signal(false);
  readonly errorMsg = signal('');
  readonly actionFeedback = signal('');
  readonly result = signal<CertificatePublic | null>(null);
  readonly integrity = signal<CertificateIntegrityResponse | null>(null);

  ngOnInit(): void {
    const paramCode = (
      this.route.snapshot.paramMap.get('code') ||
      this.route.snapshot.queryParamMap.get('code') ||
      ''
    ).trim();
    if (paramCode) {
      this.code = paramCode;
      void this.verify();
    }
  }

  async verify(): Promise<void> {
    const trimmed = this.code.trim();
    if (!trimmed) return;
    this.loading.set(true);
    this.errorMsg.set('');
    this.actionFeedback.set('');
    this.result.set(null);
    this.integrity.set(null);

    try {
      const data = await firstValueFrom(this.api.verify(trimmed));
      this.result.set(data);
      try {
        const integ = await firstValueFrom(this.api.getIntegrity(trimmed));
        this.integrity.set(integ);
      } catch {
        this.integrity.set(null);
      }
    } catch (err) {
      const httpErr = err as HttpErrorResponse;
      if (httpErr?.status === 404) {
        this.errorMsg.set('No encontramos ningún certificado con ese código.');
      } else if (httpErr?.status === 429) {
        this.errorMsg.set('Has realizado demasiadas consultas. Espera un minuto e inténtalo de nuevo.');
      } else {
        this.errorMsg.set('No se pudo verificar el código en este momento.');
      }
    } finally {
      this.loading.set(false);
    }
  }

  async downloadPdf(): Promise<void> {
    const code = this.result()?.certificate_code;
    if (!code || !isPlatformBrowser(this.platformId)) return;
    this.downloadingPdf.set(true);
    this.actionFeedback.set('');
    try {
      const blob = await firstValueFrom(
        this.api.download(code, { lang: this.pdfLang, theme: this.pdfTheme })
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${code}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
      this.actionFeedback.set('PDF oficial descargado.');
    } catch {
      this.actionFeedback.set('No se pudo descargar el PDF en este momento.');
    } finally {
      this.downloadingPdf.set(false);
    }
  }

  async downloadW3cVc(): Promise<void> {
    const code = this.result()?.certificate_code;
    if (!code || !isPlatformBrowser(this.platformId)) return;
    this.downloadingVc.set(true);
    this.actionFeedback.set('');
    try {
      const vc = await firstValueFrom(this.api.getCredential(code));
      const blob = new Blob([JSON.stringify(vc, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${code}.vc.json`;
      a.click();
      URL.revokeObjectURL(url);
      this.actionFeedback.set('Credencial W3C VC 2.0 exportada en JSON.');
    } catch {
      this.actionFeedback.set('No se pudo exportar la credencial W3C VC.');
    } finally {
      this.downloadingVc.set(false);
    }
  }

  async copyVerifyLink(): Promise<void> {
    const code = this.result()?.certificate_code;
    if (!code || !isPlatformBrowser(this.platformId)) return;
    const shareUrl = `${window.location.origin}/verify?code=${encodeURIComponent(code)}`;
    try {
      await navigator.clipboard.writeText(shareUrl);
      this.actionFeedback.set('Enlace de verificación copiado al portapapeles.');
    } catch {
      this.actionFeedback.set(`Enlace de verificación: ${shareUrl}`);
    }
  }
}
