import { ChangeDetectionStrategy, Component, inject, output } from '@angular/core';
import { A11yModule } from '@angular/cdk/a11y';
import { Router, RouterLink } from '@angular/router';
import { CheckCheck, LucideAngularModule } from 'lucide-angular';

import { StateViewComponent } from '../../../design-system';
import { Notification } from '../models';
import { NotificationsStore } from '../notifications.store';
import {
  absoluteTime,
  notificationAction,
  notificationIcon,
  notificationText,
  relativeTime,
} from '../presentation';

/**
 * Panel de la campana: los últimos avisos, sus accesos directos y "Marcar todas".
 *
 * Diálogo accesible: atrapa el foco al abrirse y lo devuelve al botón de la campana al cerrarse
 * (`cdkTrapFocus` con captura automática). Escape y el clic fuera los gestiona el topbar.
 */
@Component({
  selector: 'app-notifications-panel',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [A11yModule, RouterLink, LucideAngularModule, StateViewComponent],
  templateUrl: './notifications-panel.component.html',
  styleUrls: ['./notifications-panel.component.css'],
  host: { class: 'notif-modal' },
})
export class NotificationsPanelComponent {
  readonly store = inject(NotificationsStore);
  private readonly router = inject(Router);

  /** El panel pide cerrarse (tras navegar o con "Ver todas"). */
  readonly closed = output<void>();

  readonly icons = { CheckCheck };
  readonly text = notificationText;
  readonly icon = notificationIcon;
  readonly action = notificationAction;
  readonly when = relativeTime;
  readonly whenFull = absoluteTime;

  constructor() {
    this.store.loadRecent();
  }

  open(n: Notification): void {
    const target = notificationAction(n);
    this.store.markRead(n);
    if (target) {
      this.closed.emit();
      this.router.navigateByUrl(target.route);
    }
  }

  markRead(n: Notification): void {
    this.store.markRead(n);
  }

  markAll(): void {
    this.store.markAllRead();
  }
}
