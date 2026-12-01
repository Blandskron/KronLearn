import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChallengesApi } from '../challenges.api';
import { ToastService } from '../../../shared/services/toast.service';

/**
 * Página: Actualizar Estado de un Reto
 * -----------------------------------
 * Permite al usuario aceptar, rechazar o marcar como completado un reto.
 */
@Component({
  standalone: true,
  selector: 'app-update-challenge-status',
  imports: [CommonModule, FormsModule],
  templateUrl: './update-status.page.html',
  styleUrls: ['./update-status.page.css'],
  providers: [ChallengesApi],
})
export class UpdateChallengeStatusPage {
  private api = inject(ChallengesApi);
  private toast = inject(ToastService);

  id = '';
  status = 'accepted';
  resp = signal<any>(null);
  loading = signal(false);

  update() {
    this.loading.set(true);
    this.api.updateStatus(this.id, this.status as any).subscribe({
      next: (r) => {
        this.resp.set(r);
        this.toast.success(`Estado actualizado a "${this.status}" ✅`);
        this.loading.set(false);
      },
      error: (err) => {
        this.toast.error('Error al actualizar el reto');
        this.loading.set(false);
      },
    });
  }
}
