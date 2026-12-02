import { ChangeDetectionStrategy, Component, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Award, BookOpen, BrainCircuit, CheckCircle2, LucideAngularModule, Sparkles, TrendingUp } from 'lucide-angular';
import { BadgeComponent, BentoCardComponent } from '../../design-system';

interface TopicDemo {
  title: string;
  level: string;
  modules: string[];
}

@Component({
  selector: 'app-landing-page',
  standalone: true,
  imports: [RouterLink, LucideAngularModule, BadgeComponent, BentoCardComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <main class="kl-landing">
      <header class="kl-land-nav">
        <span class="kl-brand">KRONLEARN</span>
        <nav class="kl-land-actions" aria-label="Navegación principal">
          <a routerLink="/verify" class="kl-link">Verificar Certificado</a>
          <a routerLink="/login" class="btn btn-secondary">Iniciar sesión</a>
          <a routerLink="/register" class="btn btn-primary">Comenzar gratis</a>
        </nav>
      </header>

      <section class="kl-hero">
        <kl-badge tone="cyan">Plataforma E-Learning Adaptativa · Open Source MIT</kl-badge>
        <h1>Aprende cualquier disciplina con rutas diseñadas para tu ritmo</h1>
        <p class="kl-hero-sub">
          Desde programación e inteligencia artificial hasta finanzas personales, idiomas y liderazgo.
          Evaluación formativa por rúbricas, repaso espaciado y certificaciones verificables.
        </p>
        <div class="kl-hero-cta">
          <a routerLink="/register" class="btn btn-primary">Crear mi ruta de aprendizaje</a>
          <a routerLink="/login" class="btn btn-secondary">Ya tengo cuenta</a>
        </div>
      </section>

      <section class="kl-pillars" aria-label="Propuesta de valor">
        <kl-bento-card title="Rutas Universales" subtitle="Cualquier temática, calibrada a tu nivel inicial.">
          <lucide-icon [img]="icons.BrainCircuit" [size]="24" />
          <p>Define tu meta y ritmo; el sistema estructura módulos progresivos con objetivos claros.</p>
        </kl-bento-card>
        <kl-bento-card title="Práctica Activa y SM-2" subtitle="Retención a largo plazo comprobada.">
          <lucide-icon [img]="icons.TrendingUp" [size]="24" />
          <p>Flashcards adaptativas, notas por nivel y evaluación formativa con retroalimentación útil.</p>
        </kl-bento-card>
        <kl-bento-card title="Credenciales Verificables" subtitle="W3C Verifiable Credentials & Open Badges 3.0.">
          <lucide-icon [img]="icons.Award" [size]="24" />
          <p>Obtén certificados con firma criptográfica, QR público y descarga en PDF.</p>
        </kl-bento-card>
      </section>

      <section class="kl-explorer" aria-label="Explorador interactivo de temáticas">
        <h2>Explora una ruta de ejemplo</h2>
        <div class="kl-topic-tabs" role="tablist">
          @for (item of demos; track item.title; let idx = $index) {
            <button
              type="button"
              role="tab"
              [attr.aria-selected]="selectedIdx() === idx"
              class="kl-tab"
              [class.active]="selectedIdx() === idx"
              (click)="selectedIdx.set(idx)"
            >
              {{ item.title }}
            </button>
          }
        </div>
        <kl-bento-card [title]="demos[selectedIdx()].title" [subtitle]="demos[selectedIdx()].level">
          <ul class="kl-demo-list">
            @for (mod of demos[selectedIdx()].modules; track mod) {
              <li>
                <lucide-icon [img]="icons.CheckCircle2" [size]="16" />
                <span>{{ mod }}</span>
              </li>
            }
          </ul>
        </kl-bento-card>
      </section>
    </main>
  `,
  styles: [`
    .kl-landing { max-width: 1120px; margin: 0 auto; padding: 24px 20px 64px; display: grid; gap: 48px; }
    .kl-land-nav { display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; }
    .kl-brand { font-size: 1.35rem; font-weight: 800; letter-spacing: 0.06em; color: var(--knowledge-cyan, #22d3ee); }
    .kl-land-actions { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
    .kl-link { color: var(--text-secondary, #cbd5e1); text-decoration: none; font-weight: 600; }
    .kl-hero { display: grid; gap: 18px; justify-items: start; padding: 24px 0; }
    .kl-hero h1 { font-size: clamp(2rem, 4vw, 3rem); line-height: 1.15; margin: 0; max-width: 780px; }
    .kl-hero-sub { font-size: 1.08rem; color: var(--text-secondary, #cbd5e1); max-width: 680px; margin: 0; }
    .kl-hero-cta { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 6px; }
    .kl-pillars { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; }
    .kl-explorer { display: grid; gap: 16px; }
    .kl-explorer h2 { margin: 0; }
    .kl-topic-tabs { display: flex; gap: 10px; flex-wrap: wrap; }
    .kl-tab {
      padding: 8px 14px; border-radius: 999px; border: 1px solid var(--border-subtle, #334155);
      background: transparent; color: inherit; cursor: pointer; font-weight: 600;
    }
    .kl-tab.active { background: var(--knowledge-cyan, #0891b2); color: #0f172a; border-color: transparent; }
    .kl-demo-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }
    .kl-demo-list li { display: flex; align-items: center; gap: 8px; }
  `],
})
export class LandingPage {
  readonly icons = { BrainCircuit, TrendingUp, Award, BookOpen, Sparkles, CheckCircle2 };
  readonly selectedIdx = signal(0);
  readonly demos: TopicDemo[] = [
    {
      title: 'Programación en Python',
      level: 'Ruta sugerida · Principiante a Intermedio',
      modules: [
        'Módulo 1: Fundamentos y estructuras de datos',
        'Módulo 2: Funciones, pruebas unitarias y asincronía',
        'Módulo 3: Proyecto práctico evaluado por rúbrica',
      ],
    },
    {
      title: 'Finanzas Personales',
      level: 'Ruta sugerida · Todos los niveles',
      modules: [
        'Módulo 1: Presupuesto 50/30/20 y flujo de caja',
        'Módulo 2: Fondo de emergencia e interés compuesto',
        'Módulo 3: Planificación de metas e inversión responsable',
      ],
    },
    {
      title: 'Inglés de Negocios',
      level: 'Ruta sugerida · Intermedio',
      modules: [
        'Módulo 1: Presentaciones ejecutivas claras',
        'Módulo 2: Negociación y redacción profesional',
        'Módulo 3: Simulación de reunión con retroalimentación',
      ],
    },
  ];
}
