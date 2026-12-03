import { ChangeDetectionStrategy, Component, computed, DestroyRef, HostListener, inject, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Router, RouterModule } from '@angular/router';
import {
  Award,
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
  Swords,
  User,
  X,
} from 'lucide-angular';

import { NotificationsApi } from '../../../features/notifications/notifications.api';
import { Notification } from '../../../features/notifications/models';
import { GamificationApi, MyPoints } from '../../../features/gamification/gamification.api';
import { UserStore } from '../../../core/state/user.store';
import { AuthService } from '../../auth/auth.service';
import { AppEventsService } from '../../state/app-events.service';
import { ThemeService } from '../../../design-system';

@Component({
  selector: 'app-topbar',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, RouterModule, LucideAngularModule],
  templateUrl: './topbar.component.html',
  styleUrls: ['./topbar.component.css'],
})
export class TopbarComponent implements OnInit {
  readonly icons = {
    Award,
    Home,
    BookOpen,
    BrainCircuit,
    MessageSquare,
    Settings,
    Shield,
    SunMoon,
    Swords,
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
  private readonly destroyRef = inject(DestroyRef);
  userStore = inject(UserStore);
  readonly theme = inject(ThemeService);

  notifs = signal<Notification[]>([]);
  unreadCount = computed(() => this.notifs().filter((n) => !n.is_read).length);
  points = signal<MyPoints | null>(null);
  showModal = signal(false);
  showBurgerMenu = signal(false);
  loggingOut = signal(false);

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

    this.events.pointsUpdated$
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.refreshPoints());
    this.events.notificationsUpdated$
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.refreshNotifs());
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

  isChallengeNotification(n: Notification): boolean {
    return n.type === 'challenge_received' || n.type === 'challenge_status';
  }

  openChallengeFromNotification(n: Notification) {
    this.showModal.set(false);
    if (!n.is_read && n.id) {
      this.markOne(n.id);
    }
    this.router.navigate(['/challenges/me']);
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
    if (this.loggingOut()) return;
    this.loggingOut.set(true);
    this.authService
      .logout()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => this.loggingOut.set(false),
        error: () => this.loggingOut.set(false),
      });
  }
}
