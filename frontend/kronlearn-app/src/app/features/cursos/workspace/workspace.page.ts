import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import {
  AiDisclosureBadgeComponent,
  BadgeComponent,
  BentoCardComponent,
  ProgressTrackerComponent,
  StateViewComponent,
} from '../../../design-system';
import { Curso, CursosApi, Nivel } from '../cursos.api';
import { LessonRendererComponent } from '../components/lesson-renderer.component';
import { InteractiveSandboxComponent } from '../components/interactive-sandbox.component';

@Component({
  selector: 'app-course-workspace-page',
  standalone: true,
  imports: [
    FormsModule,
    BentoCardComponent,
    BadgeComponent,
    StateViewComponent,
    AiDisclosureBadgeComponent,
    ProgressTrackerComponent,
    LessonRendererComponent,
    InteractiveSandboxComponent,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <main class="kl-workspace" [class.kl-workspace--focus]="focusMode()">
      <header class="kl-workspace__topbar">
        <div>
          <h1>{{ curso()?.nombre || 'Aula Virtual Adaptativa' }}</h1>
          <p class="kl-muted">{{ curso()?.descripcion || 'Contenido académico estructurado y adaptativo.' }}</p>
        </div>
        <div class="kl-workspace__controls">
          <kl-ai-badge />
          <button type="button" class="btn btn-secondary" (click)="toggleFocus()">
            {{ focusMode() ? 'Salir de Concentración' : 'Modo Concentración' }}
          </button>
        </div>
      </header>

      @if (loading()) {
        <kl-state-view state="loading" />
      } @else if (errorMsg()) {
        <kl-state-view state="error" [message]="errorMsg()" (retry)="loadCourse()" />
      } @else if (!curso()) {
        <kl-state-view state="empty" title="Curso no encontrado" message="Selecciona un curso activo para abrir el aula." />
      } @else {
        <div class="kl-workspace__grid">
          @if (!focusMode()) {
            <aside class="kl-workspace__sidebar" aria-label="Niveles del curso">
              <kl-bento-card title="Ruta de Aprendizaje" [glass]="true">
                <kl-progress-tracker [completed]="completedCount()" [total]="niveles().length" />
                <ul class="kl-level-list">
                  @for (lvl of niveles(); track lvl.id; let idx = $index) {
                    <li>
                      <button
                        type="button"
                        class="kl-level-item"
                        [class.is-active]="activeIndex() === idx"
                        (click)="selectLevel(idx)"
                      >
                        <span>{{ idx + 1 }}. {{ lvl.nombre }}</span>
                        <kl-badge [tone]="lvl.superado ? 'emerald' : 'neutral'">
                          {{ lvl.superado ? 'Logrado' : 'Pendiente' }}
                        </kl-badge>
                      </button>
                    </li>
                  }
                </ul>
              </kl-bento-card>
            </aside>
          }

          <section class="kl-workspace__content">
            @if (activeLevel(); as current) {
              <kl-bento-card [title]="current.nombre" [subtitle]="'Nivel ' + (activeIndex() + 1) + ' de ' + niveles().length">
                <kl-lesson-renderer [markdown]="lessonMarkdown()" />

                <div class="kl-workspace__notes">
                  <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px;">
                    <label for="personal-notes"><strong>Notas personales (Markdown)</strong></label>
                    <button type="button" class="btn btn-secondary" (click)="exportNotesMarkdown()" [disabled]="!personalNotes.trim()">
                      Exportar .md
                    </button>
                  </div>
                  <textarea
                    id="personal-notes"
                    rows="4"
                    [(ngModel)]="personalNotes"
                    (ngModelChange)="saveCurrentNote($event)"
                    placeholder="Escribe tus ideas clave en Markdown o preguntas sobre esta lección..."
                  ></textarea>
                </div>

                <kl-interactive-sandbox
                  [courseId]="'' + (curso()?.id || 'general')"
                  [levelId]="'' + current.id"
                  [topic]="curso()?.nombre || current.nombre"
                />

                <footer class="kl-workspace__nav">
                  <button
                    type="button"
                    class="btn btn-secondary"
                    [disabled]="activeIndex() === 0"
                    (click)="selectLevel(activeIndex() - 1)"
                  >
                    Anterior
                  </button>
                  <button type="button" class="btn btn-primary" (click)="openAssessment(current.id)">
                    Evaluar este nivel
                  </button>
                  <button
                    type="button"
                    class="btn btn-secondary"
                    [disabled]="activeIndex() >= niveles().length - 1"
                    (click)="selectLevel(activeIndex() + 1)"
                  >
                    Siguiente
                  </button>
                </footer>
              </kl-bento-card>
            }
          </section>
        </div>
      }
    </main>
  `,
  styles: [`
    .kl-workspace {
      max-width: 1200px;
      margin: 0 auto;
      padding: var(--space-6);
      display: grid;
      gap: var(--space-6);
    }
    .kl-workspace--focus { max-width: 860px; }
    .kl-workspace__topbar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: var(--space-4);
    }
    .kl-workspace__controls { display: flex; gap: var(--space-3); align-items: center; }
    .kl-workspace__grid {
      display: grid;
      grid-template-columns: 320px 1fr;
      gap: var(--space-6);
      align-items: start;
    }
    .kl-workspace--focus .kl-workspace__grid { grid-template-columns: 1fr; }
    .kl-level-list {
      list-style: none;
      margin: var(--space-4) 0 0;
      padding: 0;
      display: grid;
      gap: var(--space-2);
    }
    .kl-level-item {
      width: 100%;
      justify-content: space-between;
      background: var(--bg-surface-elevated);
      color: var(--text-primary);
      border: 1px solid var(--border-subtle);
      text-align: left;
    }
    .kl-level-item.is-active { border-color: var(--kron-indigo); }
    .kl-workspace__notes {
      margin-top: var(--space-6);
      display: grid;
      gap: var(--space-2);
    }
    .kl-workspace__notes textarea {
      width: 100%;
      padding: var(--space-3);
      border-radius: var(--radius-md);
      border: 1px solid var(--border-subtle);
      background: var(--bg-canvas);
      color: var(--text-primary);
      font-family: var(--font-sans);
    }
    .kl-workspace__nav {
      margin-top: var(--space-6);
      display: flex;
      justify-content: space-between;
      gap: var(--space-3);
      flex-wrap: wrap;
    }
    .kl-muted { margin: 4px 0 0; color: var(--text-secondary); }
    @media (max-width: 900px) {
      .kl-workspace__grid { grid-template-columns: 1fr; }
    }
  `],
})
export class CourseWorkspacePage implements OnInit {
  private readonly api = inject(CursosApi);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);

  readonly loading = signal(true);
  readonly errorMsg = signal('');
  readonly curso = signal<Curso | null>(null);
  readonly activeIndex = signal(0);
  readonly focusMode = signal(false);
  personalNotes = '';

  readonly niveles = computed<Nivel[]>(() => this.curso()?.niveles ?? []);
  readonly completedCount = computed(() => this.niveles().filter((n) => n.superado).length);
  readonly activeLevel = computed<Nivel | null>(() => this.niveles()[this.activeIndex()] ?? null);

  readonly lessonMarkdown = computed(() => {
    const lvl = this.activeLevel();
    if (!lvl) return '';
    return [
      `# ${lvl.nombre}`,
      lvl.descripcion || 'Explora los conceptos clave y aplica lo aprendido en la evaluación.',
      '## Objetivos de la sesión',
      '- Comprender los fundamentos esenciales del nivel.',
      '- Relacionar la teoría con casos prácticos reales.',
      '- Verificar el dominio mediante la evaluación adaptativa.',
    ].join('\n\n');
  });

  ngOnInit(): void {
    void this.loadCourse();
  }

  async loadCourse(): Promise<void> {
    this.loading.set(true);
    this.errorMsg.set('');
    try {
      const id = Number(this.route.snapshot.paramMap.get('id'));
      const segment = (typeof localStorage !== 'undefined' ? localStorage.getItem('perfil_segmento') : null) || 'alfa';
      const cursos = await this.api.getCursos(segment);
      this.curso.set((!Number.isNaN(id) ? cursos.find((c) => c.id === id) : cursos[0]) || null);
      this.loadCurrentNote();
    } catch {
      this.errorMsg.set('No pudimos cargar el contenido del curso.');
    } finally {
      this.loading.set(false);
    }
  }

  private noteStorageKey(): string | null {
    const c = this.curso();
    const lvl = this.activeLevel();
    if (!c || !lvl) return null;
    return `kronlearn.notes.${c.id}.${lvl.id}`;
  }

  private loadCurrentNote(): void {
    const key = this.noteStorageKey();
    if (!key || typeof localStorage === 'undefined') {
      this.personalNotes = '';
      return;
    }
    this.personalNotes = localStorage.getItem(key) || '';
  }

  saveCurrentNote(value: string): void {
    const key = this.noteStorageKey();
    if (key && typeof localStorage !== 'undefined') {
      localStorage.setItem(key, value);
    }
  }

  exportNotesMarkdown(): void {
    if (typeof document === 'undefined' || !this.personalNotes.trim()) return;
    const c = this.curso();
    const lvl = this.activeLevel();
    const md = `# ${c?.nombre || 'Curso'} — ${lvl?.nombre || 'Nivel'}\n\n${this.personalNotes}\n`;
    const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `notas-nivel-${lvl?.id || 'leccion'}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  selectLevel(idx: number): void {
    if (idx >= 0 && idx < this.niveles().length) {
      this.activeIndex.set(idx);
      this.loadCurrentNote();
    }
  }

  toggleFocus(): void {
    this.focusMode.update((v) => !v);
  }

  openAssessment(nivelId: string | number): void {
    void this.router.navigate(['/cursos/niveles', nivelId, 'preguntas']);
  }
}
