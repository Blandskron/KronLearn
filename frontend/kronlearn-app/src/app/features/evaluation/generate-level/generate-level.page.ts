import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { LoaderComponent } from '../../../shared/components/loader.component';
import { ToastService } from '../../../shared/services/toast.service';
import { EvaluationApi, EvaluationGenerateLevelDto } from '../evaluation.api';
import { NotificationsApi } from '../../notifications/notifications.api';
import { NotificationType } from '../../notifications/models';
import { GamificationApi } from '../../gamification/gamification.api';
import { tokenStore } from '../../../core/auth/token.store';

@Component({
  standalone: true,
  selector: 'app-evaluation-generate-level',
  imports: [CommonModule, LoaderComponent],
  templateUrl: './generate-level.page.html',
  styleUrls: ['./generate-level.page.css'],
  providers: [EvaluationApi, NotificationsApi, GamificationApi],
})
export class GenerateLevelPage {
  private api = inject(EvaluationApi);
  private notificationsApi = inject(NotificationsApi);
  private gamificationApi = inject(GamificationApi);
  private toast = inject(ToastService);

  loading = signal(false);
  result = signal<any>(null);

  /** ===============================
   * 🔑 Obtener user_ref del token
   * =============================== */
  private getUserIdFromToken(): string {
    const accessToken = tokenStore().accessToken();
    if (!accessToken) return 'me';
    try {
      const payload = JSON.parse(atob(accessToken.split('.')[1]));
      return payload.sub || payload.user_id || 'me';
    } catch {
      return 'me';
    }
  }

  /** ===============================
   * 🧠 Generar módulo con IA (Evaluation)
   * =============================== */
  generate() {
    if (this.loading()) return;
    this.loading.set(true);

    const userId = this.getUserIdFromToken();
    const dto: EvaluationGenerateLevelDto = { user_ref: userId };

    this.api.generateLevel(dto).subscribe({
      next: (res) => {
        this.result.set(res);
        this.loading.set(false);
        const levelId = res?.level_id;

        if (!levelId) {
          this.toast.success('Preguntas generadas correctamente');
          return;
        }

        // ✅ Enviar notificación
        this.notificationsApi
          .send({
            user_ref: userId,
            type: NotificationType.MODULE_COMPLETED,
            payload: {
              message: '🎯 Módulo generado con éxito por IA',
              module_id: levelId,
            },
          })
          .subscribe({
            next: () => console.log('✅ Notificación enviada'),
            error: (e) => console.warn('⚠️ Error enviando notificación', e),
          });

        // ✅ Asignar puntos (+100)
        this.gamificationApi
          .add(userId, 100, 'ai_module_generated', levelId)
          .subscribe({
            next: () => {
              this.toast.success('🎯 Módulo completado +100 puntos 🏆');
            },
            error: (err) => {
              console.error('Error al asignar puntos:', err);
              this.toast.error('❌ Error al asignar puntos de gamificación');
            },
          });
      },
      error: (err) => {
        console.error('Error generando nivel', err);
        this.loading.set(false);
        this.result.set({ error: 'Error al generar nivel' });
        this.toast.error('❌ Error generando nivel');
      },
    });
  }
}
