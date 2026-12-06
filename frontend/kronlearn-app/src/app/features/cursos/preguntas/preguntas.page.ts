import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  Injector,
  OnInit,
  afterNextRender,
  computed,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ProgressTrackerComponent, StateViewComponent } from '../../../design-system';
import { CursosApi, Curso, EvaluacionResponse, Nivel, Pregunta } from '../cursos.api';
import { ProfileStore } from '../../profile/profile.store';
import { tokenStore } from '../../../core/auth/token.store';
import { FeedbackModalComponent } from '../components/feedback-modal/feedback-modal.component';
import { AppEventsService } from '../../../core/state/app-events.service';

const LETRAS = ['A', 'B', 'C', 'D'] as const;

/**
 * Cuestionario de una lección (auditoría learning-paths, Ciclo 4): una pregunta por pantalla como grupo de
 * radios nativo, progreso visible, volver atrás, foco en cada enunciado y errores en la propia vista. El
 * resultado se muestra en un diálogo con los datos del servidor; nada viaja en la URL.
 */
@Component({
  standalone: true,
  selector: 'app-preguntas-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './preguntas.page.html',
  styleUrls: ['./preguntas.page.css'],
  imports: [RouterLink, FeedbackModalComponent, ProgressTrackerComponent, StateViewComponent],
})
export class PreguntasPage implements OnInit {
  private readonly cursosApi = inject(CursosApi);
  private readonly profileStore = inject(ProfileStore);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly injector = inject(Injector);
  private readonly tokens = tokenStore();
  private readonly events = inject(AppEventsService);

  private readonly enunciado = viewChild<ElementRef<HTMLElement>>('enunciado');

  readonly nivelId = signal<string | null>(null);
  readonly curso = signal<Curso | null>(null);
  readonly preguntas = signal<Pregunta[]>([]);
  readonly respuestas = signal<Record<string, string>>({});
  readonly cargando = signal(true);
  readonly enviando = signal(false);
  readonly indice = signal(0);
  /** Error de carga (nivel bloqueado, sin acceso o servicio caído) y si tiene sentido reintentar. */
  readonly errorCarga = signal<string | null>(null);
  readonly cargaReintentable = signal(true);
  /** Falta elegir una respuesta en la pregunta actual. */
  readonly errorPregunta = signal<string | null>(null);
  /** El envío falló (enfriamiento, servicio caído); las respuestas se conservan. */
  readonly errorEnvio = signal<string | null>(null);
  readonly envioReintentable = signal(true);
  readonly resultado = signal<EvaluacionResponse | null>(null);

  readonly nivel = computed<Nivel | null>(
    () => this.curso()?.niveles.find((n) => String(n.id) === this.nivelId()) ?? null
  );
  readonly titulo = computed(() => {
    const nivel = this.nivel();
    return nivel ? `Evaluación · Lección ${nivel.orden}: ${nivel.nombre}` : 'Evaluación de la lección';
  });
  readonly volverA = computed(() => {
    const c = this.curso();
    return c ? ['/cursos', c.id, 'workspace'] : ['/cursos/list'];
  });
  readonly actual = computed<Pregunta | null>(() => this.preguntas()[this.indice()] ?? null);
  readonly esUltima = computed(() => this.indice() === this.preguntas().length - 1);
  readonly respondidas = computed(() => {
    const r = this.respuestas();
    return this.preguntas().filter((p) => r[String(p.id)]).length;
  });

  ngOnInit(): void {
    const nivelId = this.route.snapshot.paramMap.get('id');
    if (!nivelId) {
      void this.router.navigate(['/cursos/list']);
      return;
    }
    this.nivelId.set(nivelId);
    // Versiones anteriores guardaban aquí un resultado con cifras inventadas: se elimina.
    if (typeof localStorage !== 'undefined') localStorage.removeItem('last_evaluation');
    if (!this.tokens.accessToken()) {
      void this.router.navigate(['/login']);
      return;
    }
    // Sin perfil o con el diagnóstico pendiente, se retoma el onboarding antes de practicar.
    void this.profileStore.pendingRoute().then((route) => {
      if (route) void this.router.navigate([route]);
      else void this.cargarPreguntas();
    });
  }

  async cargarPreguntas(): Promise<void> {
    const nivelId = this.nivelId();
    if (!nivelId) return;
    this.cargando.set(true);
    this.errorCarga.set(null);
    // El curso solo da contexto (título y enlace de vuelta): si falla, el cuestionario sigue.
    void this.cursosApi
      .getCursos()
      .then((cursos) => this.curso.set(cursos.find((c) => c.niveles.some((n) => String(n.id) === nivelId)) ?? null))
      .catch(() => this.curso.set(null));
    try {
      this.preguntas.set(await this.cursosApi.getPreguntas(nivelId));
      this.indice.set(0);
    } catch (err) {
      this.errorCarga.set(mensajeDeError(err, 'No pudimos cargar las preguntas de esta lección.'));
      this.cargaReintentable.set(esReintentable(err));
    } finally {
      this.cargando.set(false);
    }
    this.enfocarEnunciado();
  }

  opciones(p: Pregunta): { letra: string; texto: string }[] {
    return LETRAS.map((letra) => ({
      letra,
      texto: (p[`respuesta_${letra.toLowerCase()}` as keyof Pregunta] as string) ?? '',
    })).filter((o) => o.texto);
  }

  seleccionar(preguntaId: string | number, opcion: string): void {
    this.respuestas.update((r) => ({ ...r, [String(preguntaId)]: opcion }));
    this.errorPregunta.set(null);
  }

  anterior(): void {
    if (this.indice() === 0 || this.enviando()) return;
    this.errorPregunta.set(null);
    this.indice.update((i) => i - 1);
    this.enfocarEnunciado();
  }

  siguiente(): void {
    const actual = this.actual();
    if (!actual || this.enviando()) return;
    if (!this.respuestas()[String(actual.id)]) {
      this.errorPregunta.set('Elige una respuesta para continuar.');
      return;
    }
    if (this.esUltima()) {
      void this.enviar();
      return;
    }
    this.indice.update((i) => i + 1);
    this.enfocarEnunciado();
  }

  async enviar(): Promise<void> {
    const nivelId = this.nivelId();
    if (!nivelId) return;
    const pendiente = this.preguntas().findIndex((p) => !this.respuestas()[String(p.id)]);
    if (pendiente >= 0) {
      this.indice.set(pendiente);
      this.errorPregunta.set('Te falta responder esta pregunta antes de enviar.');
      this.enfocarEnunciado();
      return;
    }

    this.enviando.set(true);
    this.errorEnvio.set(null);
    try {
      const result = await this.cursosApi.enviarEvaluacion({
        nivel_id: nivelId,
        respuestas: this.preguntas().map((p) => ({ pregunta_id: p.id, seleccionada: this.respuestas()[String(p.id)] })),
      });
      // Nivel aprobado en un curso certificable: el saldo de XP cambió en el servidor.
      if (result.passed && result.certifiable) this.events.emitPointsRefresh();
      this.resultado.set(result);
    } catch (err) {
      this.errorEnvio.set(mensajeDeError(err, 'No pudimos enviar tus respuestas. Inténtalo de nuevo.'));
      this.envioReintentable.set(esReintentable(err));
    } finally {
      this.enviando.set(false);
    }
  }

  closeFeedbackModal(): void {
    this.resultado.set(null);
  }

  /** Vuelve a la lección evaluada para repasar antes del siguiente intento. */
  reviewLesson(): void {
    const res = this.resultado();
    this.resultado.set(null);
    void this.router.navigate(res ? ['/cursos', res.course_id, 'workspace'] : ['/cursos/list'], {
      queryParams: res ? { nivel: res.level_id } : undefined,
    });
  }

  /** Tras aprobar, el workspace abre la siguiente lección pendiente. */
  continueCourse(): void {
    const res = this.resultado();
    this.resultado.set(null);
    void this.router.navigate(res ? ['/cursos', res.course_id, 'workspace'] : ['/cursos/list']);
  }

  openCertificate(code: string): void {
    this.resultado.set(null);
    // El código viaja como state para que no quede en la URL.
    void this.router.navigate(['/certificates/preview'], { state: { code } });
  }

  goToProgress(): void {
    this.resultado.set(null);
    void this.router.navigate(['/dashboard']);
  }

  private enfocarEnunciado(): void {
    afterNextRender(() => this.enunciado()?.nativeElement.focus(), { injector: this.injector });
  }
}

/** Mensaje del servidor (`detail.message`) o uno genérico; el 429 de enfriamiento y el 403 de nivel bloqueado se explican tal cual. */
function mensajeDeError(err: unknown, fallback: string): string {
  if (err instanceof HttpErrorResponse) {
    const detail = err.error?.detail;
    if (detail && typeof detail === 'object' && typeof detail.message === 'string') return detail.message;
    if (typeof detail === 'string' && err.status < 500) return detail;
  }
  return fallback;
}

/** Bloqueos (403), inexistentes (404) y enfriamientos (429) no se arreglan reintentando al instante. */
function esReintentable(err: unknown): boolean {
  return !(err instanceof HttpErrorResponse && [403, 404, 429].includes(err.status));
}
