import { Component, inject, signal, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChallengesApi } from '../challenges.api';
import { ToastService } from '../../../shared/services/toast.service';

@Component({
  standalone: true,
  selector: 'app-send-challenge',
  imports: [CommonModule, FormsModule],
  templateUrl: './send.page.html',
  styleUrls: ['./send.page.css'],
  providers: [ChallengesApi],
})
export class SendChallengePage implements OnInit {
  private api = inject(ChallengesApi);
  private toast = inject(ToastService);

  availableUsers = signal<any[]>([]);
  to_user_ref = '';
  module_id: string | null = null;
  message = '';
  loading = signal(false);
  sending = signal(false);

  ngOnInit() {
    this.loadAvailable();
  }

  /** Cargar usuarios disponibles para desafiar */
  loadAvailable() {
    this.loading.set(true);
    this.api.available().subscribe({
      next: (res: any) => {
        this.availableUsers.set(res.candidates || []);
        this.loading.set(false);
      },
      error: () => {
        this.toast.error('Error al cargar usuarios disponibles');
        this.loading.set(false);
      },
    });
  }

  /** Enviar desafío */
  send() {
    if (!this.to_user_ref) {
      this.toast.error('Selecciona un usuario para desafiar');
      return;
    }

    this.sending.set(true);
    this.api
      .send({
        to_user_ref: this.to_user_ref,
        module_id: this.module_id,
        payload: { message: this.message },
      })
      .subscribe({
        next: () => {
          this.toast.success('Reto enviado correctamente ✅');
          this.sending.set(false);
        },
        error: (err) => {
          this.toast.error(err.error?.detail || 'Error al enviar el reto');
          this.sending.set(false);
        },
      });
  }
}
