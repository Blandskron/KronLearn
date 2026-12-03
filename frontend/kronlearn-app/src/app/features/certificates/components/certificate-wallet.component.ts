import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';
import { DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { LucideAngularModule, Award, Download, Eye, ShieldCheck } from 'lucide-angular';
import { BadgeComponent, BentoCardComponent, StateViewComponent } from '../../../design-system';
import { CertificatePublic } from '../models';

@Component({
  selector: 'kl-certificate-wallet',
  standalone: true,
  imports: [DatePipe, RouterLink, LucideAngularModule, BentoCardComponent, BadgeComponent, StateViewComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <kl-bento-card
      title="Billetera de Certificados"
      subtitle="Credenciales verificables emitidas en tu historial académico"
      [glass]="true"
    >
      @if (loading()) {
        <kl-state-view state="loading" />
      } @else if (certificates().length === 0) {
        <kl-state-view
          state="empty"
          message="Aún no tienes certificados emitidos. Completa todos los niveles de un curso para obtener el tuyo."
        />
      } @else {
        <div class="kl-wallet-grid">
          @for (cert of certificates(); track cert.certificate_code) {
            <article class="kl-wallet-item">
              <div class="kl-wallet-item__head">
                <div class="kl-wallet-item__icon" aria-hidden="true">
                  <lucide-icon [img]="AwardIcon" [size]="20" />
                </div>
                @if (cert.status === 'revoked' || cert.valid === false) {
                  <kl-badge [tone]="cert.status === 'expired' ? 'gold' : 'danger'">
                    {{ cert.status === 'expired' ? 'Expirado' : 'Revocado' }}
                  </kl-badge>
                } @else {
                  <kl-badge tone="emerald">Válido</kl-badge>
                }
              </div>

              <h3 class="kl-wallet-item__title">{{ cert.course_name }}</h3>
              <p class="kl-wallet-item__holder">Titular: {{ cert.student_name }}</p>

              <dl class="kl-wallet-item__meta">
                <div>
                  <dt>Código</dt>
                  <dd><code>{{ cert.certificate_code }}</code></dd>
                </div>
                <div>
                  <dt>Emisión</dt>
                  <dd>{{ cert.issued_at | date: 'mediumDate' }}</dd>
                </div>
              </dl>

              <div class="kl-wallet-item__actions">
                <button
                  type="button"
                  class="kl-btn kl-btn--primary"
                  (click)="preview.emit(cert.certificate_code)"
                >
                  <lucide-icon [img]="EyeIcon" [size]="16" aria-hidden="true" />
                  <span>Vista previa</span>
                </button>
                <button
                  type="button"
                  class="kl-btn kl-btn--ghost"
                  (click)="download.emit(cert.certificate_code)"
                >
                  <lucide-icon [img]="DownloadIcon" [size]="16" aria-hidden="true" />
                  <span>PDF</span>
                </button>
                <a
                  class="kl-btn kl-btn--ghost"
                  [routerLink]="['/verify']"
                  [queryParams]="{ code: cert.certificate_code }"
                >
                  <lucide-icon [img]="ShieldCheckIcon" [size]="16" aria-hidden="true" />
                  <span>Verificar</span>
                </a>
              </div>
            </article>
          }
        </div>
      }
    </kl-bento-card>
  `,
  styles: [`
    .kl-wallet-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: var(--space-4, 1rem);
    }
    .kl-wallet-item {
      display: flex;
      flex-direction: column;
      gap: 0.65rem;
      padding: var(--space-4, 1rem);
      border-radius: var(--radius-md, 14px);
      background: var(--bg-surface-elevated);
      border: 1px solid var(--border-subtle);
    }
    .kl-wallet-item__head {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .kl-wallet-item__icon {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 36px;
      height: 36px;
      border-radius: var(--radius-sm, 10px);
      background: color-mix(in srgb, var(--kron-indigo) 14%, transparent);
      color: var(--kron-indigo);
    }
    .kl-wallet-item__title {
      margin: 0;
      font-size: 1rem;
      font-weight: 700;
      color: var(--text-primary);
    }
    .kl-wallet-item__holder {
      margin: 0;
      font-size: 0.85rem;
      color: var(--text-secondary);
    }
    .kl-wallet-item__meta {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.5rem;
      margin: 0;
      padding-top: 0.5rem;
      border-top: 1px solid var(--border-subtle);
      font-size: 0.8rem;
    }
    .kl-wallet-item__meta dt {
      color: var(--text-muted);
      font-weight: 600;
    }
    .kl-wallet-item__meta dd {
      margin: 0.15rem 0 0;
      color: var(--text-primary);
    }
    .kl-wallet-item__meta code {
      font-family: var(--font-mono, 'JetBrains Mono', monospace);
      font-size: 0.78rem;
      overflow-wrap: anywhere;
    }
    .kl-wallet-item__actions {
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
      margin-top: auto;
      padding-top: 0.5rem;
    }
    .kl-btn {
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      min-height: 40px;
      padding: 0.5rem 0.85rem;
      border-radius: var(--radius-sm, 10px);
      font-size: 0.82rem;
      font-weight: 600;
      text-decoration: none;
      cursor: pointer;
      border: 1px solid transparent;
      transition: transform 160ms ease, background-color 160ms ease;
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
export class CertificateWalletComponent {
  readonly AwardIcon = Award;
  readonly DownloadIcon = Download;
  readonly EyeIcon = Eye;
  readonly ShieldCheckIcon = ShieldCheck;

  certificates = input<CertificatePublic[]>([]);
  loading = input(false);

  preview = output<string>();
  download = output<string>();
}
