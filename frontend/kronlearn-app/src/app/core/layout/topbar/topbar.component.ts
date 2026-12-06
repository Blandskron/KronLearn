import { ChangeDetectionStrategy, Component, computed, DestroyRef, effect, HostListener, inject, OnInit, signal, untracked } from '@angular/core';
import { CommonModule } from '@angular/common';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Router, RouterModule } from '@angular/router';
import {
  Award,
  Bell,
  BookOpen,
  BrainCircuit,
  Gem,
  Home,
  LogOut,
  LucideAngularModule,
  Medal,
  Menu,
  PencilRuler,
  MessageSquare,
  Settings,
  Shield,
  SunMoon,
  Swords,
  Trophy,
  User,
  X,
} from 'lucide-angular';
import { NotificationsPanelComponent } from '../../../features/notifications/panel/notifications-panel.component';
import { NotificationsStore } from '../../../features/notifications/notifications.store';
import { formatUnreadBadge } from '../../../features/notifications/presentation';
import { ProgressStore } from '../../../features/gamification/progress.store';
import { formatXp } from '../../../features/gamification/xp';
import { UserStore } from '../../../core/state/user.store';
import { AuthService } from '../../auth/auth.service';
import { ThemeService } from '../../../design-system';

@Component({
  selector: 'app-topbar',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, RouterModule, LucideAngularModule, NotificationsPanelComponent],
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
    Trophy,
    Medal,
    PencilRuler,
  };
  readonly notifications = inject(NotificationsStore);
  readonly progress = inject(ProgressStore);
  private router = inject(Router);
  private authService = inject(AuthService);
  private readonly destroyRef = inject(DestroyRef);
  userStore = inject(UserStore);
  readonly theme = inject(ThemeService);

  /** Total de no leídas del servicio ("99+" sobre 99; vacío si no hay o aún no se conoce). */
  readonly unreadBadge = computed(() => formatUnreadBadge(this.notifications.unreadCount()));
  readonly notifTriggerLabel = computed(() => {
    const count = this.notifications.unreadCount();
    if (count === null) return 'Notificaciones';
    return count === 0 ? 'Notificaciones, ninguna sin leer' : `Notificaciones, ${count} sin leer`;
  });
  /** Región viva: anuncia solo la llegada de avisos nuevos (no cada consulta del contador). */
  readonly arrivalAnnouncement = signal('');
  /** Un error se muestra como "—", nunca como 0 XP. */
  readonly xpText = computed(() => {
    const xp = this.progress.totalXp();
    if (xp !== null) return formatXp(xp);
    return this.progress.state() === 'error' ? '— XP' : '… XP';
  });
  readonly xpAriaLabel = computed(() => {
    const xp = this.progress.totalXp();
    if (xp !== null) return `${formatXp(xp)}. Ver mi progreso`;
    return this.progress.state() === 'error' ? 'XP no disponible. Ver mi progreso' : 'Cargando XP. Ver mi progreso';
  });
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
      const notifTrigger = target.closest('.notif-trigger');

      if (!notifModal && !notifTrigger) {
        this.showModal.set(false);
      }
    }
  }

  constructor() {
    effect(() => {
      if (this.notifications.arrivals() > 0) {
        const count = untracked(() => this.notifications.unreadCount()) ?? 0;
        this.arrivalAnnouncement.set(`Tienes ${count} ${count === 1 ? 'notificación' : 'notificaciones'} sin leer`);
      }
    });
  }

  ngOnInit() {
    this.notifications.start();
    this.progress.ensureLoaded();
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
