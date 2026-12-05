import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import {
  AiDisclosureBadgeComponent,
  BadgeComponent,
  BentoCardComponent,
  ProgressTrackerComponent,
  StateViewComponent,
} from '../../../design-system';
import { SafeStorageService } from '../../../core/platform/safe-storage.service';
import { ActivitiesApi, CourseActivity } from '../activities.api';
import { Curso, CursosApi, Nivel } from '../cursos.api';
import { LessonRendererComponent } from '../components/lesson-renderer.component';
import { InteractiveSandboxComponent } from '../components/interactive-sandbox.component';
import { AppEventsService } from '../../../core/state/app-events.service';

type NoteSyncState = 'idle' | 'saving' | 'saved_cloud' | 'saved_local';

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
              <kl-bento-card [title]="current.nombre" [subtitle]="'Lección ' + (activeIndex() + 1) + ' de ' + niveles().length">
                @if (activeActivity(); as act) {
                  <div class="kl-activity-meta" aria-label="Metadatos de la actividad">
                    <kl-badge tone="indigo">{{ act.kind }}</kl-badge>
                    <kl-badge tone="cyan">~{{ act.estimated_minutes }} min</kl-badge>
                    <kl-badge [tone]="activityCompleted() ? 'emerald' : 'neutral'">
                      {{ activityCompleted() ? 'Actividad completada' : 'Avance: ' + activityProgressPct() + '%' }}
                    </kl-badge>
                  </div>
                }

                <kl-lesson-renderer [markdown]="lessonMarkdown()" />

                <div class="kl-workspace__notes">
                  <div class="kl-notes-header">
                    <label for="personal-notes"><strong>Notas personales (Markdown)</strong></label>
                    <div class="kl-notes-actions">
                      <span class="kl-sync-status" role="status" aria-live="polite">
                        @if (noteSyncState() === 'saving') {
                          Guardando...
                        } @else if (noteSyncState() === 'saved_cloud') {
                          Guardado en la nube
                        } @else if (noteSyncState() === 'saved_local') {
                          Guardado localmente
                        }
                      </span>
                      <button
                        type="button"
                        class="btn btn-secondary"
                        (click)="exportNotesMarkdown()"
                        [disabled]="!personalNotes.trim()"
                      >
                        Exportar .md
                      </button>
                    </div>
                  </div>
                  <textarea
                    id="personal-notes"
                    rows="4"
                    [(ngModel)]="personalNotes"
                    (ngModelChange)="saveCurrentNote($event)"
                    placeholder="Escribe tus ideas clave en Markdown o preguntas sobre esta lección..."
                  ></textarea>
                </div>

                @if (activeActivity(); as act) {
                  <div class="kl-activity-actions">
                    <button
                      type="button"
                      class="btn btn-secondary"
                      [disabled]="activityCompleted() || noteSyncState() === 'saving'"
                      (click)="markActivityCompleted(act)"
                    >
                      {{ activityCompleted() ? 'Lección marcada como completada' : 'Marcar lección completada' }}
                    </button>
                  </div>
                }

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
                    Evaluar esta lección (10 preguntas)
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
    .kl-activity-meta {
      display: flex;
      flex-wrap: wrap;
      gap: var(--space-2);
      margin-bottom: var(--space-4);
    }
    .kl-workspace__notes {
      margin-top: var(--space-6);
      display: grid;
      gap: var(--space-2);
    }
    .kl-notes-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: var(--space-2);
      flex-wrap: wrap;
    }
    .kl-notes-actions {
      display: flex;
      align-items: center;
      gap: var(--space-3);
    }
    .kl-sync-status {
      font-size: 0.85rem;
      color: var(--text-secondary);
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
    .kl-activity-actions {
      margin-top: var(--space-3);
      display: flex;
      justify-content: flex-end;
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
  private readonly activitiesApi = inject(ActivitiesApi);
  private readonly storage = inject(SafeStorageService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);
  private readonly events = inject(AppEventsService);

  private saveTimer: ReturnType<typeof setTimeout> | null = null;

  readonly loading = signal(true);
  readonly errorMsg = signal('');
  readonly curso = signal<Curso | null>(null);
  readonly activeIndex = signal(0);
  readonly focusMode = signal(false);
  readonly activitiesByLevel = signal<Record<string, CourseActivity>>({});
  readonly noteSyncState = signal<NoteSyncState>('idle');
  personalNotes = '';

  readonly niveles = computed<Nivel[]>(() => this.curso()?.niveles ?? []);
  readonly completedCount = computed(() => this.niveles().filter((n) => n.superado).length);
  readonly activeLevel = computed<Nivel | null>(() => this.niveles()[this.activeIndex()] ?? null);
  readonly activeActivity = computed<CourseActivity | null>(() => {
    const lvl = this.activeLevel();
    if (!lvl) return null;
    return this.activitiesByLevel()[String(lvl.id)] ?? null;
  });
  readonly activityProgressPct = computed(() =>
    Math.round(this.activeActivity()?.my_progress?.progress_ratio ?? 0)
  );
  readonly activityCompleted = computed(() => this.activityProgressPct() >= 100);

  readonly lessonMarkdown = computed(() => {
    const lvl = this.activeLevel();
    if (!lvl) return '';
    const act = this.activeActivity();
    if (act?.content_markdown?.trim()) {
      return act.content_markdown;
    }
    return [
      `# ${lvl.nombre}`,
      act?.instructions || lvl.descripcion || 'Explora los conceptos clave y aplica lo aprendido en la evaluación.',
      '## Objetivos de la sesión',
      '- Comprender los fundamentos esenciales de la lección.',
      '- Relacionar la teoría con casos prácticos reales.',
      '- Verificar el dominio mediante la evaluación de 10 preguntas.',
    ].join('\n\n');
  });

  constructor() {
    this.destroyRef.onDestroy(() => {
      if (this.saveTimer !== null) {
        clearTimeout(this.saveTimer);
        this.saveTimer = null;
      }
    });
  }

  ngOnInit(): void {
    void this.loadCourse();
  }

  async loadCourse(): Promise<void> {
    this.loading.set(true);
    this.errorMsg.set('');
    try {
      const idParam = this.route.snapshot.paramMap.get('id');
      const segment = this.storage.getLocal('perfil_segmento') || 'alfa';
      const cursos = await this.api.getCursos(segment);
      const selected =
        (idParam ? cursos.find((c) => String(c.id) === String(idParam)) : cursos[0]) || null;
      this.curso.set(selected);

      if (selected) {
        await this.loadCourseActivities(String(selected.id));
      }
      this.loadCurrentNote();
    } catch {
      this.errorMsg.set('No pudimos cargar el contenido del curso.');
    } finally {
      this.loading.set(false);
    }
  }

  private async loadCourseActivities(courseId: string): Promise<void> {
    try {
      const list = await this.activitiesApi.listByCourse(courseId);
      const byLevel: Record<string, CourseActivity> = {};
      for (const act of list) {
        if (!byLevel[String(act.level_id)]) {
          byLevel[String(act.level_id)] = act;
        }
      }
      this.activitiesByLevel.set(byLevel);
    } catch {
      this.activitiesByLevel.set({});
    }
  }

  private noteStorageKey(): string | null {
    const c = this.curso();
    const lvl = this.activeLevel();
    if (!c || !lvl) return null;
    return `kronlearn.notes.${c.id}.${lvl.id}`;
  }

  private loadCurrentNote(): void {
    const act = this.activeActivity();
    const key = this.noteStorageKey();
    const localNote = key ? this.storage.getLocal(key) || '' : '';
    const cloudNote = act?.my_progress?.notes ?? '';
    this.personalNotes = cloudNote || localNote;
    this.noteSyncState.set(cloudNote ? 'saved_cloud' : 'idle');
  }

  saveCurrentNote(value: string): void {
    const key = this.noteStorageKey();
    if (key) {
      this.storage.setLocal(key, value);
    }

    const act = this.activeActivity();
    if (!act) {
      this.noteSyncState.set('saved_local');
      return;
    }

    this.noteSyncState.set('saving');
    if (this.saveTimer !== null) clearTimeout(this.saveTimer);
    this.saveTimer = setTimeout(() => {
      void this.persistNoteToCloud(act, value);
    }, 800);
  }

  private async persistNoteToCloud(act: CourseActivity, notes: string): Promise<void> {
    try {
      const ratio = Math.max(act.my_progress?.progress_ratio ?? 0, notes.trim() ? 50 : 0);
      const saved = await this.activitiesApi.saveProgress(act.id, {
        progress_ratio: ratio,
        notes,
        artifacts: act.my_progress?.artifacts ?? {},
      });
      this.patchActivityProgress(act.level_id, saved);
      this.noteSyncState.set('saved_cloud');
    } catch {
      this.noteSyncState.set('saved_local');
    }
  }

  async markActivityCompleted(act: CourseActivity): Promise<void> {
    this.noteSyncState.set('saving');
    try {
      const saved = await this.activitiesApi.saveProgress(act.id, {
        progress_ratio: 100,
        notes: this.personalNotes || act.my_progress?.notes || null,
        artifacts: act.my_progress?.artifacts ?? {},
      });
      this.patchActivityProgress(act.level_id, saved);
      this.noteSyncState.set('saved_cloud');
      // Actividad completada: cuenta para la racha en gamificación.
      this.events.emitPointsRefresh();
    } catch {
      this.noteSyncState.set('saved_local');
    }
  }

  private patchActivityProgress(levelId: string, progress: CourseActivity['my_progress']): void {
    this.activitiesByLevel.update((map) => {
      const existing = map[String(levelId)];
      if (!existing) return map;
      return {
        ...map,
        [String(levelId)]: { ...existing, my_progress: progress },
      };
    });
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
