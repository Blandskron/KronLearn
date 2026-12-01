import { Component, inject, OnInit, signal } from '@angular/core';
import { CommonModule, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChallengesApi } from '../challenges.api';
import { ToastService } from '../../../shared/services/toast.service';

/**
 * Página: Retos
 * -----------------
 * Muestra los retos donde el usuario participa
 * y permite enviar nuevos desafíos a usuarios del mismo nivel.
 */
@Component({
  standalone: true,
  selector: 'app-my-challenges',
  imports: [CommonModule, FormsModule, DatePipe],
  templateUrl: './my-challenges.page.html',
  styleUrls: ['./my-challenges.page.css'],
  providers: [ChallengesApi],
})
export class MyChallengesPage implements OnInit {
  private api = inject(ChallengesApi);
  private toast = inject(ToastService);

  // Estado reactivo
  data = signal<any[]>([]);
  available = signal<any[]>([]);
  loading = signal(false);
  sending = signal(false);

  to_user_ref = '';
  message = '';

  ngOnInit() {
    this.loadChallenges();
    this.loadAvailable();
  }

  /** 🔹 Cargar mis desafíos */
  loadChallenges() {
    this.loading.set(true);
    this.api.mine().subscribe({
      next: (res) => {
        this.data.set(res);
        this.loading.set(false);
      },
      error: () => {
        this.toast.error('Error al cargar retos');
        this.loading.set(false);
      },
    });
  }

  /** 🔹 Cargar usuarios disponibles */
  loadAvailable() {
    this.api.available().subscribe({
      next: (res: any) => {
        this.available.set(res.candidates || []);
      },
      error: () => this.toast.error('Error al cargar usuarios disponibles'),
    });
  }

  /** ⚔️ Enviar un nuevo reto */
  send() {
    if (!this.to_user_ref) {
      this.toast.error('Selecciona un usuario para desafiar');
      return;
    }

    this.sending.set(true);
    this.api
      .send({
        to_user_ref: this.to_user_ref,
        module_id: null,
        payload: { message: this.message },
      })
      .subscribe({
        next: () => {
          this.toast.success('Reto enviado correctamente ✅');
          this.sending.set(false);
          this.to_user_ref = '';
          this.message = '';
          this.loadChallenges();
        },
        error: (err) => {
          this.toast.error(err.error?.detail || 'Error al enviar reto');
          this.sending.set(false);
        },
      });
  }

  /** 🟢 Aceptar reto */
  accept(id: string) {
    this.api.updateStatus(id, 'accepted').subscribe({
      next: () => {
        this.toast.success('Reto aceptado 🎯');
        this.loadChallenges();
      },
      error: () => this.toast.error('Error al aceptar el reto'),
    });
  }

  /** 🟣 Completar reto */
  complete(id: string) {
    this.api.updateStatus(id, 'completed').subscribe({
      next: () => {
        this.toast.success('Reto completado 🎉');
        this.loadChallenges();
      },
      error: () => this.toast.error('Error al completar el reto'),
    });
  }

  trackById = (_: number, item: any) => item.id;
}
