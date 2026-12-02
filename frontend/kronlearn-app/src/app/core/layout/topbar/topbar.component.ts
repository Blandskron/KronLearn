import { Component, computed, OnInit, inject, signal, OnDestroy, HostListener } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';
import {
  Bell,
  BookOpen,
  BrainCircuit,
  CheckCheck,
  Gem,
  Home,
  LogOut,
  LucideAngularModule,
  Menu,
  MessageSquare,
  Settings,
  Shield,
  SunMoon,
  User,
  X,
} from 'lucide-angular';

import { NotificationsApi } from '../../../features/notifications/notifications.api';
import { Notification } from '../../../features/notifications/models';
import { GamificationApi, MyPoints } from '../../../features/gamification/gamification.api';
import { UserStore } from '../../../core/state/user.store';
import { AuthService } from '../../auth/auth.service';
import { tokenStore } from '../../auth/token.store';
import { AppEventsService } from '../../state/app-events.service';
import { ThemeService } from '../../../design-system';

@Component({
  selector: 'app-topbar',
  standalone: true,
  imports: [CommonModule, RouterModule, LucideAngularModule],
  templateUrl: './topbar.component.html',
  styleUrls: ['./topbar.component.css'],
  providers: [NotificationsApi, GamificationApi],
})
export class TopbarComponent implements OnInit, OnDestroy {
  readonly icons = {
    Home,
    BookOpen,
    BrainCircuit,
    MessageSquare,
    Settings,
    Shield,
    SunMoon,
    Bell,
    Gem,
    LogOut,
    Menu,
    X,
    User,
    CheckCheck,
  };
  private notifsApi = inject(NotificationsApi);
  private gamificationApi = inject(GamificationApi);
  private events = inject(AppEventsService);
  private router = inject(Router);
  private authService = inject(AuthService);
  userStore = inject(UserStore);
  readonly theme = inject(ThemeService);

  notifs = signal<Notification[]>([]);
  unreadCount = computed(() => this.notifs().filter((n) => !n.is_read).length);
  points = signal<MyPoints | null>(null);
  showModal = signal(false);
  showBurgerMenu = signal(false);

  private subs: Subscription[] = [];

  @HostListener('document:keydown.escape')
  onEscapeKey() {
    this.showModal.set(false);
    this.showBurgerMenu.set(false);
  }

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

  /** 🤖 Navega al Chat de Acompañamiento y Feedback */
  goToChat() {
    const userName = this.userStore.user()?.username || 'Estudiante';
    this.router.navigate(['/coaching/chats'], { queryParams: { name: userName } });
  }

  logout() {
    this.authService.logout().subscribe();
  }
}
