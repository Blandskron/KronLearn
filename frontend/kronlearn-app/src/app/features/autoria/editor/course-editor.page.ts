import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { BadgeComponent, StateViewComponent } from '../../../design-system';
import { LessonRendererComponent } from '../../cursos/components/lesson-renderer.component';
import {
  AuthoringCourse,
  CatalogApi,
  CatalogDraft,
  DraftLevel,
  DraftQuestion,
  MIN_LESSONS_FOR_CERTIFICATE,
  MIN_QUESTIONS_PER_LEVEL,
  emptyLevel,
  emptyQuestion,
  mensajeServidor,
} from '../../cursos/catalog.api';

export const LETRAS = ['A', 'B', 'C', 'D'] as const;

/**
 * Estudio de autoría (auditoría learning-paths, Ciclo 5): varias lecciones, preguntas con la respuesta correcta
 * elegida por el autor y vista previa como la verá el estudiante. El servidor dice qué falta para publicar;
 * publicar congela una versión y no cambia los cursos de quienes ya se inscribieron.
 */
@Component({
  standalone: true,
  selector: 'app-course-editor-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, RouterLink, BadgeComponent, StateViewComponent, LessonRendererComponent],
  templateUrl: './course-editor.page.html',
  styleUrls: ['./course-editor.page.css'],
})
export class CourseEditorPage implements OnInit {
  private readonly api = inject(CatalogApi);
  private readonly route = inject(ActivatedRoute);

  readonly letras = LETRAS;
  get minPreguntas(): number {
    return MIN_QUESTIONS_PER_LEVEL;
  }
  get minLecciones(): number {
    return MIN_LESSONS_FOR_CERTIFICATE;
  }

  readonly course = signal<AuthoringCourse | null>(null);
  /** Copia editable del borrador: los campos se enlazan con ngModel y cada cambio marca `dirty`. */
  draft: CatalogDraft = { topic: '', title: '', description: '', levels: [] };
  readonly version = signal(0); // se incrementa en cada cambio estructural para refrescar la vista
  readonly selected = signal(0);
  readonly dirty = signal(false);
  readonly loading = signal(true);
  readonly loadError = signal<string | null>(null);
  readonly busy = signal<'save' | 'publish' | 'archive' | null>(null);
  readonly actionError = signal<string | null>(null);
  readonly notice = signal<string | null>(null);
  readonly preview = signal(false);
  readonly showKey = signal(false);
  readonly confirmArchive = signal(false);

  readonly level = computed<DraftLevel | null>(() => {
    this.version();
    return this.draft.levels[this.selected()] ?? null;
  });
  readonly issues = computed(() => this.course()?.publish_issues ?? []);

  ngOnInit(): void {
    void this.load();
  }

  async load(): Promise<void> {
    const id = this.route.snapshot.paramMap.get('id');
    if (!id) return;
    this.loading.set(true);
    this.loadError.set(null);
    try {
      this.adopt(await this.api.get(id));
    } catch (err) {
      this.loadError.set(mensajeServidor(err, 'No pudimos abrir este curso.'));
    } finally {
      this.loading.set(false);
    }
  }

  // ── Edición ────────────────────────────────────────────────────────────────────────────────────────────
  touch(): void {
    this.dirty.set(true);
    this.notice.set(null);
  }

  private changed(): void {
    this.version.update((v) => v + 1);
    this.touch();
  }

  selectLevel(index: number): void {
    this.selected.set(index);
    this.confirmArchive.set(false);
  }

  addLevel(): void {
    this.draft.levels.push(emptyLevel());
    this.selected.set(this.draft.levels.length - 1);
    this.changed();
  }

  removeLevel(index: number): void {
    this.draft.levels.splice(index, 1);
    this.selected.set(Math.max(0, Math.min(index, this.draft.levels.length - 1)));
    this.changed();
  }

  moveLevel(index: number, delta: -1 | 1): void {
    const target = index + delta;
    if (target < 0 || target >= this.draft.levels.length) return;
    const [lvl] = this.draft.levels.splice(index, 1);
    this.draft.levels.splice(target, 0, lvl);
    this.selected.set(target);
    this.changed();
  }

  addQuestion(level: DraftLevel): void {
    level.questions.push(emptyQuestion());
    this.changed();
  }

  removeQuestion(level: DraftLevel, index: number): void {
    level.questions.splice(index, 1);
    this.changed();
  }

  setKey(question: DraftQuestion, letter: string): void {
    question.correct_option = letter;
    this.touch();
  }

  objectives(level: DraftLevel): string {
    return level.learning_objectives.join('\n');
  }

  setObjectives(level: DraftLevel, text: string): void {
    level.learning_objectives = text.split('\n').map((o) => o.trim()).filter(Boolean).slice(0, 12);
    this.touch();
  }

  previewOptions(question: DraftQuestion): { letra: string; texto: string }[] {
    return LETRAS.map((letra) => ({ letra, texto: (question.options[letra] ?? '').trim() })).filter((o) => o.texto);
  }

  // ── Acciones ───────────────────────────────────────────────────────────────────────────────────────────
  async save(): Promise<boolean> {
    const course = this.course();
    if (!course || this.busy()) return false;
    if (this.draft.topic.trim().length < 2 || this.draft.title.trim().length < 2) {
      this.actionError.set('El tema y el título necesitan al menos 2 caracteres.');
      return false;
    }
    this.busy.set('save');
    this.actionError.set(null);
    try {
      this.adopt(await this.api.save(course.id, this.payload()));
      this.notice.set('Borrador guardado.');
      return true;
    } catch (err) {
      this.actionError.set(mensajeServidor(err, 'No pudimos guardar el borrador. Tus cambios siguen aquí.'));
      return false;
    } finally {
      this.busy.set(null);
    }
  }

  /** Guarda si hay cambios y publica; si falta algo, muestra la lista del servidor y no publica. */
  async publish(): Promise<void> {
    if (this.dirty() && !(await this.save())) return;
    const course = this.course();
    if (!course || this.busy()) return;
    if (course.publish_issues.length) {
      this.actionError.set('Todavía no se puede publicar: revisa la lista de pendientes.');
      return;
    }
    this.busy.set('publish');
    this.actionError.set(null);
    try {
      const published = await this.api.publish(course.id);
      this.adopt(published);
      this.notice.set(
        `Publicaste la versión ${published.published_version}. Quienes ya estaban inscritos conservan la versión que recibieron.`
      );
    } catch (err) {
      this.actionError.set(mensajeServidor(err, 'No pudimos publicar el curso.'));
    } finally {
      this.busy.set(null);
    }
  }

  async archive(): Promise<void> {
    const course = this.course();
    if (!course || this.busy()) return;
    this.confirmArchive.set(false);
    this.busy.set('archive');
    this.actionError.set(null);
    try {
      this.adopt(await this.api.archive(course.id));
      this.notice.set('Curso archivado: ya no aparece en el catálogo. Los inscritos lo conservan.');
    } catch (err) {
      this.actionError.set(mensajeServidor(err, 'No pudimos archivar el curso.'));
    } finally {
      this.busy.set(null);
    }
  }

  private payload(): CatalogDraft {
    return {
      topic: this.draft.topic.trim(),
      title: this.draft.title.trim(),
      description: this.draft.description.trim(),
      levels: this.draft.levels.map((lvl) => ({
        ...lvl,
        passing_threshold: Number(lvl.passing_threshold) || 0,
        estimated_minutes: Math.min(600, Math.max(1, Math.round(Number(lvl.estimated_minutes) || 20))),
        questions: lvl.questions.map((q) => ({ ...q, options: { ...q.options } })),
      })),
    };
  }

  private adopt(course: AuthoringCourse): void {
    this.course.set(course);
    this.draft = structuredClone({
      topic: course.topic,
      title: course.title,
      description: course.description,
      levels: course.levels.map((lvl) => ({
        ...lvl,
        content_markdown: lvl.content_markdown ?? '',
        estimated_minutes: lvl.estimated_minutes ?? 20,
        // El editor muestra siempre cuatro casillas; las vacías se descartan al publicar.
        questions: lvl.questions.map((q) => ({ ...q, options: { A: '', B: '', C: '', D: '', ...q.options } })),
      })),
    });
    this.selected.set(Math.min(this.selected(), Math.max(0, this.draft.levels.length - 1)));
    this.version.update((v) => v + 1);
    this.dirty.set(false);
  }
}
