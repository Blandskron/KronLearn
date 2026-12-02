import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { Meta, Title } from '@angular/platform-browser';
import { RouterLink } from '@angular/router';
import { AiDisclosureBadgeComponent, BadgeComponent, BentoCardComponent, KlIconComponent, ThemeService } from '../../design-system';

interface TopicDemo {
  title: string;
  level: string;
  icon: string;
  modules: string[];
}

interface FaqItem {
  q: string;
  a: string;
}

@Component({
  selector: 'app-landing-page',
  standalone: true,
  imports: [RouterLink, BadgeComponent, BentoCardComponent, AiDisclosureBadgeComponent, KlIconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="kl-landing-shell">
      <header class="kl-land-nav">
        <a routerLink="/" class="kl-brand">KRONLEARN</a>
        <nav class="kl-land-links" aria-label="Secciones de la página">
          <a href="#como-funciona">Cómo funciona</a>
          <a href="#disciplinas">Disciplinas</a>
          <a href="#transparencia-ia">Transparencia IA</a>
          <a href="#faq">FAQ</a>
        </nav>
        <nav class="kl-land-actions" aria-label="Acceso y herramientas">
          <a routerLink="/verify" class="kl-link">Verificar Certificado</a>
          <button
            type="button"
            class="btn btn-secondary"
            (click)="theme.toggleTheme()"
            [attr.aria-label]="'Cambiar tema, actual: ' + theme.resolvedTheme()"
            [title]="'Tema: ' + theme.resolvedTheme()"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="4" />
              <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
            </svg>
          </button>
          <a routerLink="/login" class="btn btn-secondary">Iniciar sesión</a>
          <a routerLink="/register" class="btn btn-primary">Comenzar gratis</a>
        </nav>
      </header>

      <main id="main-content" class="kl-landing">
        <!-- Hero -->
        <section class="kl-hero-grid">
          <div class="kl-hero">
            <kl-badge tone="cyan">Plataforma E-Learning Adaptativa · Open Source MIT</kl-badge>
            <h1>Aprende cualquier disciplina con rutas diseñadas para tu ritmo</h1>
            <p class="kl-hero-sub">
              Desde programación, física y matemáticas hasta finanzas personales, idiomas y liderazgo.
              Generación multi-idioma, evaluación formativa por rúbricas, repaso espaciado y certificados verificables.
            </p>
            <div class="kl-hero-cta">
              <a routerLink="/register" class="btn btn-primary">Crear mi ruta de aprendizaje</a>
              <a routerLink="/login" class="btn btn-secondary">Ya tengo cuenta</a>
            </div>
          </div>
          <div class="kl-hero-visual">
            <kl-icon
              name="hero-adaptive-learning"
              category="illustrations"
              [size]="360"
              [decorative]="false"
              label="Mapa interactivo de rutas de aprendizaje adaptativo"
            />
            <div class="kl-kroni-badge">
              <kl-icon name="kroni-welcome" category="mascot" [size]="64" [decorative]="true" />
              <div>
                <strong>Kroni</strong>
                <span>Tu compañero de estudio adaptativo</span>
              </div>
            </div>
          </div>
        </section>

        <!-- Cómo funciona -->
        <section id="como-funciona" class="kl-section" aria-label="Cómo funciona KronLearn">
          <h2>Cómo funciona en 3 pasos</h2>
          <div class="kl-pillars">
            <kl-bento-card title="1. Diagnóstico y meta libre" subtitle="Sin límites de categorías ni disciplinas.">
              <kl-icon name="universal-topic" category="subjects" [size]="48" [decorative]="true" />
              <p>Elige cualquier temática, tu idioma preferido, tu nivel previo y tu ritmo de estudio.</p>
            </kl-bento-card>
            <kl-bento-card title="2. Ruta adaptativa multi-idioma" subtitle="Módulos progresivos, práctica y flashcards SM-2.">
              <kl-icon name="programming" category="subjects" [size]="48" [decorative]="true" />
              <p>Recibe lecciones estructuradas, práctica activa y acompañamiento conversacional para resolver dudas.</p>
            </kl-bento-card>
            <kl-bento-card title="3. Rúbricas y credenciales" subtitle="W3C Verifiable Credentials & verificación pública.">
              <kl-icon name="medal-gold" category="achievements" [size]="48" [decorative]="true" />
              <p>Supera evaluaciones formativas con retroalimentación clara y obtén certificados verificables en PDF.</p>
            </kl-bento-card>
          </div>
        </section>

        <!-- Explorador multidisciplinario -->
        <section id="disciplinas" class="kl-section" aria-label="Explorador interactivo de temáticas">
          <h2>Explora una ruta de ejemplo (vista demostrativa)</h2>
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
          <kl-bento-card [title]="demos[selectedIdx()].title" [subtitle]="demos[selectedIdx()].level" [glass]="true">
            <ul class="kl-demo-list">
              @for (mod of demos[selectedIdx()].modules; track mod) {
                <li>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
                  </svg>
                  <span>{{ mod }}</span>
                </li>
              }
            </ul>
          </kl-bento-card>
        </section>

        <!-- Transparencia sobre IA -->
        <section id="transparencia-ia" class="kl-section" aria-label="Transparencia sobre el uso de inteligencia artificial">
          <kl-bento-card title="Transparencia sobre Inteligencia Artificial" subtitle="Diseño centrado en el estudiante y verificación humana." [glass]="true">
            <div card-actions>
              <kl-ai-badge />
            </div>
            <p class="kl-transparency-text">
              KronLearn utiliza inteligencia artificial para proponer rutas curriculares, redactar explicaciones y entregar
              retroalimentación formativa por rúbricas. El contenido generado por IA puede requerir validación adicional
              en temas críticos, y toda evaluación automatizada admite revisión humana conforme a buenas prácticas de privacidad y transparencia.
            </p>
          </kl-bento-card>
        </section>

        <!-- FAQ -->
        <section id="faq" class="kl-section" aria-label="Preguntas frecuentes">
          <h2>Preguntas frecuentes</h2>
          <div class="kl-faq-list">
            @for (item of faqs; track item.q; let idx = $index) {
              <div class="kl-faq-item">
                <button
                  type="button"
                  class="kl-faq-trigger"
                  [attr.aria-expanded]="openFaq() === idx"
                  (click)="toggleFaq(idx)"
                >
                  <span>{{ item.q }}</span>
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <polyline points="6 9 12 15 18 9" />
                  </svg>
                </button>
                @if (openFaq() === idx) {
                  <p class="kl-faq-answer">{{ item.a }}</p>
                }
              </div>
            }
          </div>
        </section>
      </main>

      <footer class="kl-footer">
        <div class="kl-footer-inner">
          <div>
            <strong class="kl-brand">KRONLEARN</strong>
            <p class="kl-footer-note">Plataforma E-Learning Adaptativa · Software Open Source bajo licencia MIT.</p>
          </div>
          <nav class="kl-footer-links" aria-label="Enlaces legales y de producto">
            <a routerLink="/verify">Verificar Certificado</a>
            <a routerLink="/login">Iniciar sesión</a>
            <a routerLink="/register">Crear cuenta</a>
            <a href="#transparencia-ia">Transparencia IA</a>
          </nav>
        </div>
      </footer>
    </div>
  `,
  styles: [`
    .kl-landing-shell { min-height: 100vh; display: flex; flex-direction: column; }
    .kl-land-nav {
      max-width: 1120px; width: 100%; margin: 0 auto; padding: 20px 24px;
      display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
    }
    .kl-brand {
      font-family: var(--font-display); font-weight: 800; font-size: 1.25rem; letter-spacing: 0.08em;
      text-decoration: none; background: var(--brand-gradient);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
    }
    .kl-land-links, .kl-land-actions { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
    .kl-land-links a, .kl-link { color: var(--text-secondary); text-decoration: none; font-weight: 600; font-size: 0.92rem; }
    .kl-land-links a:hover, .kl-link:hover { color: var(--accent-primary); }
    .kl-landing { max-width: 1120px; width: 100%; margin: 0 auto; padding: 24px 24px 64px; display: grid; gap: 64px; flex: 1; }
    .kl-hero-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 36px; align-items: center; }
    .kl-hero { display: grid; gap: 18px; justify-items: start; }
    .kl-hero h1 { font-size: clamp(2rem, 4vw, 3.1rem); line-height: 1.12; margin: 0; }
    .kl-hero-sub { color: var(--text-secondary); font-size: 1.05rem; margin: 0; }
    .kl-hero-cta { display: flex; gap: 12px; flex-wrap: wrap; }
    .kl-hero-visual { display: flex; flex-direction: column; align-items: center; gap: 16px; }
    .kl-kroni-badge {
      display: flex; align-items: center; gap: 12px; padding: 10px 16px;
      border-radius: var(--radius-lg); background: var(--bg-glass);
      border: 1px solid var(--border-subtle); box-shadow: var(--shadow-soft);
    }
    .kl-kroni-badge div { display: flex; flex-direction: column; font-size: 0.85rem; }
    .kl-kroni-badge span { color: var(--text-muted); }
    .kl-section { display: grid; gap: 20px; }
    .kl-section h2 { margin: 0; font-size: clamp(1.4rem, 2.5vw, 1.9rem); }
    .kl-pillars { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; }
    .kl-topic-tabs { display: flex; gap: 10px; flex-wrap: wrap; }
    .kl-tab {
      padding: 8px 14px; border-radius: var(--radius-full); border: 1px solid var(--border-subtle);
      background: transparent; color: var(--text-primary); cursor: pointer; font-weight: 600;
    }
    .kl-tab.active { background: var(--accent-primary-solid); color: #ffffff; border-color: transparent; }
    .kl-demo-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }
    .kl-demo-list li { display: flex; align-items: center; gap: 8px; }
    .kl-transparency-text { margin: 0; color: var(--text-secondary); line-height: 1.65; }
    .kl-faq-list { display: grid; gap: 12px; }
    .kl-faq-item {
      border-radius: var(--radius-md); background: var(--bg-surface);
      border: 1px solid var(--border-subtle); overflow: hidden;
    }
    .kl-faq-trigger {
      width: 100%; display: flex; align-items: center; justify-content: space-between;
      padding: 16px 20px; background: transparent; color: var(--text-primary);
      border: none; text-align: left; font-weight: 600; cursor: pointer;
    }
    .kl-faq-answer { margin: 0; padding: 0 20px 16px; color: var(--text-secondary); }
    .kl-footer { border-top: 1px solid var(--border-subtle); background: var(--bg-surface); padding: 28px 24px; }
    .kl-footer-inner {
      max-width: 1120px; margin: 0 auto; display: flex; align-items: center;
      justify-content: space-between; gap: 16px; flex-wrap: wrap;
    }
    .kl-footer-note { margin: 6px 0 0; font-size: 0.85rem; color: var(--text-muted); }
    .kl-footer-links { display: flex; gap: 16px; flex-wrap: wrap; }
    .kl-footer-links a { color: var(--text-secondary); text-decoration: none; font-size: 0.9rem; }
    .kl-footer-links a:hover { color: var(--accent-primary); }
  `],
})
export class LandingPage implements OnInit {
  private readonly title = inject(Title);
  private readonly meta = inject(Meta);
  readonly theme = inject(ThemeService);
  readonly selectedIdx = signal(0);
  readonly openFaq = signal<number | null>(0);

  readonly demos: TopicDemo[] = [
    {
      title: 'Programación en Python',
      level: 'Ruta sugerida · Principiante a Intermedio',
      icon: 'programming',
      modules: [
        'Módulo 1: Fundamentos y estructuras de datos',
        'Módulo 2: Funciones, pruebas unitarias y asincronía',
        'Módulo 3: Proyecto práctico evaluado por rúbrica',
      ],
    },
    {
      title: 'Finanzas Personales',
      level: 'Ruta sugerida · Todos los niveles',
      icon: 'universal-topic',
      modules: [
        'Módulo 1: Presupuesto 50/30/20 y flujo de caja',
        'Módulo 2: Fondo de emergencia e interés compuesto',
        'Módulo 3: Planificación de metas e inversión responsable',
      ],
    },
    {
      title: 'Física y Ciencias',
      level: 'Ruta sugerida · Multi-idioma',
      icon: 'universal-topic',
      modules: [
        'Módulo 1: Cinemática, fuerzas y conservación de energía',
        'Módulo 2: Electromagnetismo aplicado y ondas',
        'Módulo 3: Resolución de problemas con evaluación formativa',
      ],
    },
  ];

  readonly faqs: FaqItem[] = [
    {
      q: '¿Qué temáticas puedo aprender en KronLearn?',
      a: 'Cualquier disciplina científica, tecnológica, artística, académica o profesional. No estás limitado a un catálogo cerrado.',
    },
    {
      q: '¿Puedo elegir el idioma en el que se generan los cursos?',
      a: 'Sí. Puedes seleccionar español, inglés, portugués, francés, alemán o italiano al configurar tu perfil o al generar un nuevo curso.',
    },
    {
      q: '¿Cómo se verifican los certificados emitidos?',
      a: 'Cada certificado incluye un código único verificable públicamente en /verify con firma criptográfica y descarga en PDF.',
    },
  ];

  ngOnInit(): void {
    this.title.setTitle('KronLearn — Plataforma E-Learning Adaptativa con IA (Open Source)');
    this.meta.updateTag({
      name: 'description',
      content: 'Aprende cualquier disciplina con rutas personalizadas multi-idioma, evaluación por rúbricas y certificados verificables.',
    });
  }

  toggleFaq(idx: number): void {
    this.openFaq.set(this.openFaq() === idx ? null : idx);
  }
}
