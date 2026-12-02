import { Component, OnInit, inject, signal, OnDestroy, HostListener } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';

import { NotificationsApi } from '../../../features/notifications/notifications.api';
import { Notification } from '../../../features/notifications/models';
import { GamificationApi, MyPoints } from '../../../features/gamification/gamification.api';
import { UserStore } from '../../../core/state/user.store';
import { tokenStore } from '../../auth/token.store';
import { AppEventsService } from '../../state/app-events.service';
import { ThemeService } from '../../../design-system';

@Component({
  selector: 'app-topbar',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './topbar.component.html',
  styleUrls: ['./topbar.component.css'],
  providers: [NotificationsApi, GamificationApi],
})
export class TopbarComponent implements OnInit, OnDestroy {
  private notifsApi = inject(NotificationsApi);
  private gamificationApi = inject(GamificationApi);
  private events = inject(AppEventsService);
  private router = inject(Router);
  userStore = inject(UserStore);
  readonly theme = inject(ThemeService);

  notifs = signal<Notification[]>([]);
  points = signal<MyPoints | null>(null);
  showModal = signal(false);
  showBurgerMenu = signal(false);

  private subs: Subscription[] = [];

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: MouseEvent) {
    const target = event.target as HTMLElement;

    // Close notifications if clicking outside
    if (this.showModal()) {
      const notifModal = target.closest('.notif-modal');
      const notifTrigger = target.closest('.stat.streak');

      if (!notifModal && !notifTrigger) {
        this.showModal.set(false);
      }
    }
  }

  ngOnInit() {
    this.refreshAll();

    this.subs.push(
      this.events.pointsUpdated$.subscribe(() => this.refreshPoints()),
      this.events.notificationsUpdated$.subscribe(() => this.refreshNotifs())
    );
  }

  ngOnDestroy() {
    this.subs.forEach((s) => s.unsubscribe());
  }

  toggleModal() {
    this.showModal.update((v) => !v);
  }

  toggleBurgerMenu() {
    this.showBurgerMenu.update((v) => !v);
  }

  closeBurgerMenu() {
    this.showBurgerMenu.set(false);
  }

  /** 🧠 Navega al módulo Coach */
  goToCoach() {
    this.router.navigate(['/coaching/coach']);
  }

  /** 🎯 Navega al módulo Entrenamiento */
  goToEntrenamiento() {
    this.router.navigate(['/entrenamiento/list']);
  }

  refreshAll() {
    this.refreshNotifs();
    this.refreshPoints();
  }

  refreshNotifs() {
    this.notifsApi.mine().subscribe((d) => this.notifs.set(d.items || []));
  }

  refreshPoints() {
    this.gamificationApi.points().subscribe((d: MyPoints) => this.points.set(d));
  }

  markAll() {
    this.notifsApi.markAll().subscribe(() => this.refreshNotifs());
  }

  markOne(id: number) {
    this.notifsApi.markOne(id).subscribe(() => this.refreshNotifs());
  }

  /** 💬 Navega al módulo Discusión */
  goToDiscusion() {
    this.router.navigate(['/discusion']);
  }

  logout() {
    this.userStore.clear();
    this.router.navigate(['/login']);
  }
}
