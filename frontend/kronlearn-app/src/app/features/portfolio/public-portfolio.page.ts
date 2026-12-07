import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { Meta, Title } from '@angular/platform-browser';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Award, CheckCircle2, ExternalLink, LucideAngularModule } from 'lucide-angular';
import { BadgeComponent, BentoCardComponent } from '../../design-system';

@Component({
  selector: 'app-public-portfolio-page',
  standalone: true,
  imports: [RouterLink, LucideAngularModule, BentoCardComponent, BadgeComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <main class="kl-portfolio">
      <header class="kl-port-header">
        <div>
          <kl-badge tone="emerald">Portafolio Público Verificado</kl-badge>
          <h1>&#64;{{ handle() }}</h1>
          <p class="kl-port-sub">
            Competencias demostradas y credenciales verificables en estándar W3C VC 2.0 / Open Badges 3.0.
          </p>
        </div>
        <div class="kl-port-actions">
          <a routerLink="/verify" class="btn btn-primary">
            <lucide-icon [img]="icons.ExternalLink" [size]="16" />
            <span>Verificar código</span>
          </a>
          <a routerLink="/" class="btn btn-secondary">Inicio</a>
        </div>
      </header>

      <section class="kl-port-grid" aria-label="Insignias y credenciales">
        <kl-bento-card title="Certificaciones y Logros" subtitle="Verificación criptográfica activa">
          <p>
            Usa el código único de certificado (<code>CERT-YYYY-XXXXXX</code>) en el verificador público para
            validar integridad SHA-256 y estado de revocación en tiempo real.
          </p>
          <div class="kl-port-badges">
            <kl-badge tone="cyan">W3C Verifiable Credentials 2.0</kl-badge>
            <kl-badge tone="emerald">Open Badges 3.0</kl-badge>
          </div>
        </kl-bento-card>

        <kl-bento-card title="Compartir en LinkedIn" subtitle="Metadatos OpenGraph habilitados">
          <p>
            Esta URL pública incluye etiquetas OpenGraph dinámicas para mostrar tu perfil de aprendizaje
            al compartir tus logros profesionales.
          </p>
        </kl-bento-card>
      </section>
    </main>
  `,
  styles: [`
    .kl-portfolio { max-width: 960px; margin: 0 auto; padding: 32px 20px; display: grid; gap: 24px; }
    .kl-port-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; flex-wrap: wrap; }
    .kl-port-header h1 { margin: 8px 0 4px; font-size: 2rem; }
    .kl-port-sub { margin: 0; color: var(--text-secondary, var(--text-muted)); max-width: 580px; }
    .kl-port-actions { display: flex; gap: 10px; flex-wrap: wrap; }
    .kl-port-actions a { display: inline-flex; align-items: center; gap: 6px; }
    .kl-port-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; }
    .kl-port-badges { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
  `],
})
export class PublicPortfolioPage implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly title = inject(Title);
  private readonly meta = inject(Meta);

  readonly icons = { Award, CheckCircle2, ExternalLink };
  readonly handle = signal('estudiante');

  ngOnInit(): void {
    const h = this.route.snapshot.paramMap.get('handle') || 'estudiante';
    this.handle.set(h);
    const pageTitle = `${h} — Portafolio de Competencias | KronLearn`;
    this.title.setTitle(pageTitle);
    this.meta.updateTag({ property: 'og:title', content: pageTitle });
    this.meta.updateTag({
      property: 'og:description',
      content: `Explora las credenciales verificables y logros de @${h} en KronLearn.`,
    });
    this.meta.updateTag({ property: 'og:type', content: 'profile' });
  }
}
