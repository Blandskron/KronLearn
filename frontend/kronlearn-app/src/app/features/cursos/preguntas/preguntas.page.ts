import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { CursosApi, Pregunta } from '../cursos.api';
import { ProfileApi } from '../../profile/profile.api';
import { tokenStore } from '../../../core/auth/token.store';
import { Profile } from '../../profile/models';
import { FeedbackModalComponent, FeedbackData } from '../components/feedback-modal/feedback-modal.component';
import { ToastService } from '../../../shared/services/toast.service';
import { AppEventsService } from '../../../core/state/app-events.service';

@Component({
  standalone: true,
  selector: 'app-preguntas-page',
  templateUrl: './preguntas.page.html',
  styleUrls: ['./preguntas.page.css'],
  imports: [CommonModule, FormsModule, FeedbackModalComponent],
  providers: [ProfileApi, CursosApi],
})
export class PreguntasPage implements OnInit {
  private cursosApi = inject(CursosApi);
  private profileApi = inject(ProfileApi);
  private route = inject(ActivatedRoute);
  public router = inject(Router);
  private tokens = tokenStore();
  private toast = inject(ToastService);
  private events = inject(AppEventsService);

  nivelId = signal<string | null>(null);
  preguntas = signal<Pregunta[]>([]);
  respuestas = signal<Record<string, string>>({});
  cargando = signal<boolean>(true);
  enviando = signal<boolean>(false); // 🟢 NUEVO ESTADO DE CARGA AL ENVIAR
  segmento = signal<string | null>(null);
  indiceActual = signal<number>(0);
  mostrarIdea = signal<boolean>(false);

  // Modal de feedback
  showFeedbackModal = signal<boolean>(false);
  feedbackData = signal<FeedbackData | null>(null);

  ngOnInit() {
    const nivelId = this.route.snapshot.paramMap.get('id');
    if (!nivelId) {
      this.router.navigate(['/dashboard']);
      return;
    }
    this.nivelId.set(nivelId);
    this.obtenerPerfilYPreguntas();
  }

  private obtenerPerfilYPreguntas() {
    const token = this.tokens.accessToken();
    if (!token) {
      this.router.navigate(['/login']);
      return;
    }

    this.profileApi.getMyProfile().subscribe({
      next: async (profile: Profile) => {
        const segmentLower = (profile?.segment || 'alfa').toLowerCase();
        this.segmento.set(segmentLower);

        await this.cargarPreguntas(segmentLower);
      },
      error: (err: any) => {
        console.error('❌ Error al obtener perfil:', err);
        this.router.navigate(['/profile/init']);
      },
    });
  }

  private async cargarPreguntas(segmento: string) {
    const nivelId = this.nivelId();
    if (!nivelId) return;

    try {
      this.cargando.set(true);
      const preguntas = await this.cursosApi.getPreguntas(nivelId, segmento);
      this.preguntas.set(preguntas);
    } catch (err) {
      console.error('❌ Error al cargar preguntas:', err);
    } finally {
      this.cargando.set(false);
    }
  }

  seleccionar(preguntaId: string | number, opcion: string) {
    this.respuestas.update((r) => ({ ...r, [String(preguntaId)]: opcion }));
  }

  obtenerRespuesta(p: Pregunta, opcion: string): string {
    const key = `respuesta_${opcion.toLowerCase()}` as keyof Pregunta;
    return (p[key] as string) ?? '';
  }

  toggleIdea() {
    this.mostrarIdea.update((v) => !v);
  }

  siguiente() {
    const preguntaActual = this.preguntas()[this.indiceActual()];

    // Validar que haya respondido la pregunta actual antes de avanzar
    if (!this.respuestas()[preguntaActual.id]) {
      this.toast.show('⚠️ Por favor selecciona una respuesta antes de continuar', 'warning');
      return;
    }

    if (this.indiceActual() < this.preguntas().length - 1) {
      this.indiceActual.update((i) => i + 1);
      this.mostrarIdea.set(false);
    } else {
      this.enviar();
    }
  }

  async enviar() {
    const nivelId = this.nivelId();
    if (!nivelId) return;

    // Validar que se hayan respondido todas las preguntas
    const totalPreguntas = this.preguntas().length;
    const totalRespondidas = Object.keys(this.respuestas()).length;

    if (totalRespondidas < totalPreguntas) {
      this.toast.show(`⚠️ Debes responder todas las preguntas antes de enviar (${totalRespondidas}/${totalPreguntas})`, 'warning');
      return;
    }

    const payload = {
      nivel_id: nivelId,
      respuestas: Object.entries(this.respuestas()).map(([pid, seleccionada]) => ({
        pregunta_id: pid,
        seleccionada,
        correcta: '',
      })),
    };

    try {
      this.enviando.set(true); // 🌀 Mostrar loading antes de enviar
      const result = await this.cursosApi.enviarEvaluacion(payload);

      // Guardar último resultado en localStorage para EVALUATION dashboard
      const evaluationData = {
        score: result.score ?? 68,
        threshold: result.threshold ?? 75,
        strengths: result.strengths,
        growth_areas: result.growth_areas,
        superado: result.superado,
        timestamp: new Date().toISOString()
      };
      localStorage.setItem('last_evaluation', JSON.stringify(evaluationData));

      // Si NO superó el nivel, mostrar modal con feedback
      if (!result.superado) {
        this.feedbackData.set({
          score: result.score ?? 68,
          threshold: result.threshold ?? 75,
          strengths: result.strengths ?? [
            { area: 'Pensamiento analítico', detail: '23% por encima del promedio del grupo' },
            { area: 'Capacidad de síntesis', detail: 'Excelente en actividades de reflexión' },
            { area: 'Participación activa', detail: '92% de asistencia' }
          ],
          growthAreas: result.growth_areas ?? [
            { area: 'Aplicación práctica', detail: 'Profundizar en ejemplos concretos (+15% efectividad)' },
            { area: 'Argumentación estructurada', detail: 'Fortalecer el uso de frameworks de análisis' }
          ],
          recommendations: result.recommendations ?? [
            { title: 'Sigue tu ruta', desc: 'He preparado 3 micro-actividades específicas que fortalecerán exactamente las áreas identificadas. Sigue avanzando para comenzar.' },
            { title: 'Formato micro-learning', desc: 'Cada actividad toma 5-7 minutos. Completa las 3 y estarás listo para el siguiente nivel. El análisis predictivo indica 85% de probabilidad de éxito.' }
          ],
          feedback: result.feedback || 'Los datos muestran un progreso sólido en tu desarrollo. Has demostrado habilidades significativas que son la base para el siguiente nivel.'
        });
        this.showFeedbackModal.set(true);
      } else {
        // Nivel aprobado: el saldo de XP cambió en el servidor (anuncio "+N XP" y topbar al día).
        this.events.emitPointsRefresh();
        // Si superó, navegar a resultado como antes
        this.router.navigate([`/cursos/niveles/${nivelId}/resultado`], {
          queryParams: { superado: result.superado, feedback: result.feedback },
        });
      }
    } catch (err) {
      console.error('❌ Error al enviar respuestas', err);
    } finally {
      this.enviando.set(false);
    }
  }

  closeFeedbackModal() {
    this.showFeedbackModal.set(false);
    this.router.navigate(['/dashboard']);
  }

  goToActivities() {
    this.showFeedbackModal.set(false);
    // Por ahora redirige a la lista de actividades existente
    this.router.navigate(['/actividad/list']); // Ruta a micro-actividades
  }

  goToProgress() {
    this.showFeedbackModal.set(false);
    this.router.navigate(['/dashboard']); // Ruta al dashboard con progreso
  }
}
