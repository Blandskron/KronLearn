import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { BadgeComponent, BentoCardComponent, StateViewComponent } from '../../design-system';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';

interface VerifyResult {
  valid: boolean;
  certificate_code?: string;
  student_name?: string;
  course_name?: string;
  issued_at?: string;
}

@Component({
  selector: 'app-public-verify-page',
  standalone: true,
  imports: [FormsModule, BentoCardComponent, BadgeComponent, StateViewComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <main class="kl-verify-wrap">
      <kl-bento-card
        title="Verificación Pública de Certificados"
        subtitle="KronLearn — Autonomous Adaptive Learning · Valida la autenticidad de un certificado emitido."
        [glass]="true"
      >
        <form class="kl-verify-form" (ngSubmit)="verify()">
          <label for="cert-code" class="sr-only">Código de certificado</label>
          <input
            id="cert-code"
            name="code"
            type="text"
            [(ngModel)]="code"
            placeholder="Ej: CERT-2026-AB12CD34EF"
            required
          />
          <button type="submit" class="btn btn-primary" [disabled]="loading()">Verificar</button>
        </form>

        @if (loading()) {
          <kl-state-view state="loading" />
        } @else if (errorMsg()) {
          <kl-state-view state="error" [message]="errorMsg()" (retry)="verify()" />
        } @else if (result(); as res) {
          <div class="kl-verify-result">
            @if (res.valid) {
              <kl-badge tone="emerald">Certificado Válido</kl-badge>
              <p><strong>Titular:</strong> {{ res.student_name }}</p>
              <p><strong>Curso:</strong> {{ res.course_name }}</p>
              <p><strong>Código:</strong> <code>{{ res.certificate_code }}</code></p>
            } @else {
              <kl-badge tone="gold">Código no encontrado o inválido</kl-badge>
            }
          </div>
        }
      </kl-bento-card>
    </main>
  `,
  styles: [`
    .kl-verify-wrap {
      max-width: 640px;
      margin: var(--space-12) auto;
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
      gap: var(--space-2);
    }
    .sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
    }
  `],
})
export class PublicVerifyPage implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly route = inject(ActivatedRoute);
  private readonly services = inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  code = '';

  ngOnInit(): void {
    const queryCode = this.route.snapshot.queryParamMap.get('code')?.trim();
    if (queryCode) {
      this.code = queryCode;
      void this.verify();
    }
  }
  readonly loading = signal(false);
  readonly errorMsg = signal('');
  readonly result = signal<VerifyResult | null>(null);

  async verify(): Promise<void> {
    const trimmed = this.code.trim();
    if (!trimmed) return;
    this.loading.set(true);
    this.errorMsg.set('');
    this.result.set(null);
    try {
      const data = await firstValueFrom(
        this.http.get<VerifyResult>(`${this.services.certificates}/api/v1/certificates/verify/${encodeURIComponent(trimmed)}`)
      );
      this.result.set(data);
    } catch {
      this.errorMsg.set('No se pudo verificar el código en este momento.');
    } finally {
      this.loading.set(false);
    }
  }
}
