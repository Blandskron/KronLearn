import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { NotificationsApi } from '../notifications.api';
import { Notification, notificationTypeLabel } from '../models';

@Component({
  standalone: true,
  selector: 'app-inbox',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, RouterLink],
  templateUrl: './inbox.page.html',
  styleUrls: ['./inbox.page.css'],
})
export class InboxPage {
  private api = inject(NotificationsApi);
  readonly typeLabel = notificationTypeLabel;
  data = signal<Notification[]>([]);
  loading = signal(false);
  errorMsg = signal('');

  refresh() {
    this.loading.set(true);
    this.errorMsg.set('');
    this.api.mine().subscribe({
      next: (d) => {
        this.data.set(d?.items ?? []);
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
