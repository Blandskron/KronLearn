import { ChangeDetectionStrategy, Component, DestroyRef, HostListener, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { ToastService } from '../shared/services/toast.service';
import { EvaluationApi } from '../features/evaluation/evaluation.api';
import { CurriculumApi, CurriculumRecommendation } from '../features/curriculum/curriculum.api';
import { NotificationsApi } from '../features/notifications/notifications.api';
import { GamificationApi } from '../features/gamification/gamification.api';
import { UserStore } from '../core/state/user.store';
import { ProfileApi } from '../features/profile/profile.api';
import { CursosApi, Curso, Nivel } from '../features/cursos/cursos.api';
import { ActivitiesApi, ProgressSummary } from '../features/cursos/activities.api';
import { EntrenamientoApi, Competencia } from '../features/entrenamiento/entrenamiento.api';
import { AiCourseGeneratorComponent } from '../features/curriculum/components/ai-course-generator.component';
import { AiDisclosureBadgeComponent } from '../design-system';

@Component({
  standalone: true,
  selector: 'app-dashboard',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, RouterModule, AiCourseGeneratorComponent, AiDisclosureBadgeComponent],
  templateUrl: './dashboard.page.html',
  styleUrls: ['./dashboard.page.css'],
  providers: [NotificationsApi, GamificationApi, EntrenamientoApi],
})
export class DashboardPage implements OnInit {
  private evaluationApi = inject(EvaluationApi);
  private curriculumApi = inject(CurriculumApi);
  private notificationsApi = inject(NotificationsApi);
  private gamificationApi = inject(GamificationApi);
  private profileApi = inject(ProfileApi);
  private toast = inject(ToastService);
  private router = inject(Router);
  private userStore = inject(UserStore);
  private cursosApi = inject(CursosApi);
  private activitiesApi = inject(ActivitiesApi);
  private entrenamientoApi = inject(EntrenamientoApi);
  private destroyRef = inject(DestroyRef);

  loading = signal(true);
  aiLoading = signal(false);
  activitySummary = signal<ProgressSummary | null>(null);

  // === EVALUATION ===
  showEvaluationModal = signal(false);
  cursos = signal<Curso[]>([]);
  stats = signal<{ done: number; pending: number; pct: number }>({
    done: 0,
    pending: 0,
    pct: 0,
  });
  evaluationLastScore = signal<number>(0);
  evaluationStrengths = signal<{ name: string; score: number }[]>([]);
  evaluationWeeklyProgress = signal<number>(0);

  // === CERTIFICACIONES ===
  certStats = signal<{ completed: number; total: number; pct: number }>({
    completed: 0,
    total: 0,
    pct: 0,
  });

  // === CURRICULUM ===
  showCurriculumModal = signal(false);
  competencias = signal<Competencia[]>([]);
  planEntrenamiento = signal<string[]>([]);
  recommendations = signal<CurriculumRecommendation[]>([]);

  ngOnInit() {
    this.checkProfileStatus();
    // Dar tiempo para que el DOM se renderice antes de animar
    setTimeout(() => {
      void this.loadCursosProgreso();
      void this.loadActivitySummary();
    }, 100);
  }

  private async loadActivitySummary() {
    try {
      const summary = await this.activitiesApi.getProgressSummary();
      this.activitySummary.set(summary);
    } catch {
      this.activitySummary.set(null);
    }
  }

  /** 🔍 Verifica si el usuario tiene un perfil cognitivo */
  private checkProfileStatus() {
    if (typeof window !== 'undefined') {
      localStorage.removeItem('profile');
    }
    this.profileApi.getMyProfile().pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (profile) => {
        const p = profile as { id?: number | string; profile_id?: string; segment?: string; target_topic?: string } | null;
        if (p && (p.profile_id || p.id) && (p.target_topic || p.segment)) {
          this.loading.set(false);
        } else {
          this.toast.info('Completa tu perfil cognitivo para continuar.');
          this.router.navigateByUrl('/profile/init');
        }
      },
      error: (err) => {
        console.warn('🧠 No hay perfil creado → redirigiendo a Init');
        if (err.status === 404 || err.error?.detail === 'Perfil no encontrado') {
          this.router.navigateByUrl('/profile/init');
        } else {
          console.error('❌ Error al verificar perfil:', err);
          this.loading.set(false);
          this.toast.error('Error al consultar tu perfil.');
        }
      },
    });
  }

  /** 🚀 Redirige al chat de COACHING */
  goToCoachingChat() {
    const user = this.userStore.user();
    const userName = user?.username;
    if (!userName) {
      this.toast.show('⚠️ No se pudo obtener el nombre del usuario.');
      return;
    }
    this.router.navigate(['/coaching/chats'], {
      queryParams: { name: userName },
    });
  }

  // ===========================================================
  // 📊 INTEGRACIÓN DE EVALUATION
  // ===========================================================
  private async loadCursosProgreso() {
    try {
      const segmento =
        localStorage.getItem('perfil_segmento')?.toLowerCase() || 'alfa';
      const data = await this.cursosApi.getCursos(segmento);

      const cursosProcesados = data.map((c) => {
        const superado = c.niveles.length >= 10 && c.niveles.every((n) => n.superado);
        return { ...c, superado, bloqueado: false };
      });

      this.cursos.set(cursosProcesados);

      const done = cursosProcesados.filter((c) => c.superado).length;
      const pending = cursosProcesados.length - done;
      const pct = cursosProcesados.length
        ? Math.round((done / cursosProcesados.length) * 100)
        : 0;

      this.stats.set({ done, pending, pct });

      // Calcular stats de certificaciones con delay para animar
      const completed = cursosProcesados.filter((c) => c.superado).length;
      const total = cursosProcesados.length;
      const certPct = total ? Math.round((completed / total) * 100) : 0;

      // Forzar animación con setTimeout
      setTimeout(() => {
        this.certStats.set({ completed, total, pct: certPct });
      }, 50);
    } catch (err) {
      console.error('❌ Error al cargar progreso de cursos:', err);
    }
  }

  /** 🎓 Navega a la página de certificaciones */
  goToCertificaciones() {
    this.router.navigate(['/mis-certificaciones']);
  }

  async openEvaluationModal() {
    this.showEvaluationModal.set(true);

    // Cargar datos dinámicos del último progreso
    await this.loadEvaluationDynamicData();
  }

  /** Carga analítica real de competencias desde evaluación */
  private async loadEvaluationDynamicData(): Promise<void> {
    try {
      const analytics = await firstValueFrom(this.evaluationApi.getCompetencyAnalytics());
      this.evaluationLastScore.set(Math.round(analytics.average_score ?? 0));
      this.evaluationStrengths.set(
        (analytics.competencies ?? []).map((c) => ({
          name: c.name,
          score: Math.round(c.average_score),
        }))
      );
      if (typeof window !== 'undefined') {
        const currentDone = this.stats().done;
        const previousDone = parseInt(localStorage.getItem('previous_done') || '0', 10);
        this.evaluationWeeklyProgress.set(Math.max(0, currentDone - previousDone));
        localStorage.setItem('previous_done', currentDone.toString());
      }
    } catch {
      this.evaluationStrengths.set([]);
    }
  }

  closeEvaluationModal() {
    this.showEvaluationModal.set(false);
  }

  // ===========================================================
  // 🧭 INTEGRACIÓN DE CURRICULUM — Modal con plan de entrenamiento
  // ===========================================================
  @HostListener('document:keydown.escape')
  onEscapeKey(): void {
    if (this.showEvaluationModal()) {
      this.closeEvaluationModal();
    }
    if (this.showCurriculumModal()) {
      this.closeCurriculumModal();
    }
  }

  async openCurriculumModal() {
    try {
      this.showCurriculumModal.set(true);

      const user = this.userStore.user();
      const userId = user?.username || 'demo-user';

      // Obtener cursos disponibles para mapear recomendaciones
      const segmento =
        (typeof window !== 'undefined' ? localStorage.getItem('perfil_segmento') : null)?.toLowerCase() || 'alfa';
      const cursosDisponibles = this.cursos().length > 0
        ? this.cursos()
        : await this.cursosApi.getCursos(segmento);

      // Intentar obtener recomendaciones del backend
      try {
        const response = await this.curriculumApi.getRecommendedPath(userId);

        if (response.recommendations && response.recommendations.length > 0) {
          // Mapear recomendaciones a cursos/niveles específicos
          const recommendationsWithResources = this.mapRecommendationsToCourses(
            response.recommendations.slice(0, 3),
            cursosDisponibles
          );
          this.recommendations.set(recommendationsWithResources);
        } else {
          // Si no hay recomendaciones, usar datos mock con cursos reales
          this.recommendations.set(this.getMockRecommendations(cursosDisponibles));
        }
      } catch (apiErr) {
        console.warn('⚠️ Recomendaciones curriculares no disponibles, usando fallback local:', apiErr);
        this.recommendations.set(this.getMockRecommendations(cursosDisponibles));
      }
    } catch (err) {
      console.error('❌ Error al cargar recomendaciones curriculares:', err);
      this.toast.error('No se pudieron cargar las recomendaciones.');
    }
  }

  closeCurriculumModal() {
    this.showCurriculumModal.set(false);
  }

  /** 🎯 Navega a actividades y cierra modal */
  goToActividades() {
    this.closeCurriculumModal();
    this.router.navigate(['/actividad/list']);
  }

  /** 🎯 Navega a la recomendación específica */
  navigateToRecommendation(rec: CurriculumRecommendation) {
    console.log('🎯 [v2] Navegando a recomendación:', rec);
    this.closeCurriculumModal();

    // Si tiene resource_id y resource_type, navegar al recurso específico
    if (rec.resource_id && rec.resource_type) {
      if (rec.resource_type === 'curso' || rec.resource_type === 'level') {
        const targetRoute = `/cursos/niveles/${rec.resource_id}/preguntas`;
        console.log(`✅ [v2] Navegando a nivel específico: ${targetRoute}`);
        this.router.navigate(['/cursos/niveles', rec.resource_id, 'preguntas']);
      } else {
        // Para cualquier otro tipo (actividad, etc.), ir a cursos/list
        console.log('⚠️ [v2] Tipo de recurso no reconocido, navegando a /cursos/list');
        this.router.navigate(['/cursos/list']);
      }
    } else {
      // Si no tiene resource_id, siempre ir a cursos/list (ruta estable)
      console.log('⚠️ [v2] Sin resource_id, navegando a /cursos/list');
      this.router.navigate(['/cursos/list']);
    }
  }

  /** 📚 Navega a cursos y cierra modal */
  goToCursos() {
    this.closeCurriculumModal();
    this.router.navigate(['/cursos/list']);
  }

  /** 🎯 Genera plan personalizado de entrenamiento según temas del curso */
  private generarPlanEntrenamiento(competencias: Competencia[]): string[] {
    const totalHoras = Math.max(1, Math.min(4, Math.ceil(competencias.length * 0.5)));
    const plan: string[] = [];

    plan.push(`⏱️ Dedica unas ${totalHoras} hrs semanales a entrenar estos temas:`);
    plan.push(`💡 Comienza a un ritmo constante y progresivo.\n`);

    competencias.forEach((c, i) => {
      const minutos = 15;
      plan.push(`🗓️ Día ${i + 1}: ${minutos} min → ${c.competencia}`);
    });

    return plan;
  }

  /** 🎯 Mapea recomendaciones genéricas a cursos/niveles específicos */
  private mapRecommendationsToCourses(
    recommendations: CurriculumRecommendation[],
    cursos: Curso[]
  ): CurriculumRecommendation[] {
    // Obtener niveles no completados y disponibles (no bloqueados)
    const nivelesDisponibles: { nivel: Nivel; curso: Curso }[] = [];

    cursos.forEach(curso => {
      curso.niveles
        .filter(nivel => !nivel.superado && !nivel.bloqueado)
        .forEach(nivel => nivelesDisponibles.push({ nivel, curso }));
    });

    // Si no hay niveles disponibles, retornar recomendaciones sin modificar
    if (nivelesDisponibles.length === 0) {
      console.warn('⚠️ No hay niveles disponibles para mapear');
      return recommendations;
    }

    // Mapear cada recomendación a un nivel específico
    return recommendations.map((rec, index) => {
      const nivelIndex = index % nivelesDisponibles.length;
      const { nivel, curso } = nivelesDisponibles[nivelIndex];

      return {
        ...rec,
        title: `${curso.nombre} - ${nivel.nombre}`,
        description: nivel.descripcion || rec.description,
        resource_id: nivel.id,
        resource_type: 'level' as const,
        competencia: curso.nombre
      };
    });
  }

  /** 📋 Obtiene recomendaciones mock como fallback */
  private getMockRecommendations(cursos: Curso[]): CurriculumRecommendation[] {
    // Obtener niveles no completados
    const nivelesDisponibles: { nivel: Nivel; curso: Curso }[] = [];

    cursos.forEach(curso => {
      curso.niveles
        .filter(nivel => !nivel.superado && !nivel.bloqueado)
        .forEach(nivel => nivelesDisponibles.push({ nivel, curso }));
    });

    // Si hay niveles disponibles, crear recomendaciones basadas en ellos
    if (nivelesDisponibles.length >= 2) {
      const rec1 = nivelesDisponibles[0];
      const rec2 = nivelesDisponibles[Math.min(1, nivelesDisponibles.length - 1)];

      return [
        {
          title: `${rec1.curso.nombre} - ${rec1.nivel.nombre}`,
          description: rec1.nivel.descripcion || 'Basado en tu perfil y progreso reciente, este módulo fortalecerá tu competencia clave para el siguiente nivel.',
          priority: 'high',
          impact_level: 'Alto',
          resource_id: rec1.nivel.id,
          resource_type: 'level',
          competencia: rec1.curso.nombre
        },
        {
          title: `${rec2.curso.nombre} - ${rec2.nivel.nombre}`,
          description: rec2.nivel.descripcion || 'Complementa tu aprendizaje con práctica enfocada en esta área.',
          priority: 'medium',
          impact_level: 'Medio',
          resource_id: rec2.nivel.id,
          resource_type: 'level',
          competencia: rec2.curso.nombre
        }
      ];
    }

    // Fallback si no hay niveles disponibles
    return [
      {
        title: 'Toma de Decisiones bajo Presión',
        description: 'Basado en tu perfil y progreso reciente, este módulo fortalecerá tu competencia clave para el siguiente nivel.',
        priority: 'high',
        impact_level: 'Alto'
      },
      {
        title: 'Gestión de Conflictos en Equipos',
        description: 'Complementa tu aprendizaje en trabajo en equipo con técnicas prácticas de mediación.',
        priority: 'medium',
        impact_level: 'Medio'
      }
    ];
  }

}
