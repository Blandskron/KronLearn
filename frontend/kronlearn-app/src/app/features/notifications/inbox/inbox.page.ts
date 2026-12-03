import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { NotificationsApi } from '../notifications.api';

@Component({
  standalone: true,
  selector: 'app-inbox',
  imports: [CommonModule, RouterLink],
  templateUrl: './inbox.page.html',
  styleUrls: ['./inbox.page.css'],
  providers: [NotificationsApi],
})
export class InboxPage {
  private api = inject(NotificationsApi);
  data = signal<any[]>([]);
  loading = signal(false);
  errorMsg = signal('');

  refresh() {
    this.loading.set(true);
    this.errorMsg.set('');
    this.api.mine().subscribe({
      next: (d: any) => {
        this.data.set(d?.items || d || []);
        this.loading.set(false);
      },
      error: () => {
        this.errorMsg.set('No se pudieron cargar tus notificaciones.');
        this.loading.set(false);
      },
    });
  }

  markAll() {
    this.api.markAll().subscribe({
      next: () => this.refresh(),
      error: () => this.errorMsg.set('Error al marcar notificaciones.'),
    });
  }

  mark(id: number) {
    this.api.markOne(id).subscribe({
      next: () => this.refresh(),
      error: () => this.errorMsg.set('Error al marcar la notificación.'),
    });
  }

  constructor() {
    this.refresh();
  }
}
