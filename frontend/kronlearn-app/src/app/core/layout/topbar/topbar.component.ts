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
  type LucideIconData,
  Medal,
  GraduationCap,
  Sparkles,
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
import { KlStatPillComponent, ThemeService } from '../../../design-system';

interface NavItem {
  path: string;
  label: string;
  short: string;
  icon: LucideIconData;
  tone: 'brand' | 'info' | 'ai' | 'warning' | 'energy' | 'danger' | 'neutral';
}

@Component({
  selector: 'app-topbar',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, RouterModule, LucideAngularModule, NotificationsPanelComponent, KlStatPillComponent],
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
  GraduationCap,
  Sparkles,
    PencilRuler,
  };
  /** Destinos principales: barra lateral (escritorio) y menú lateral (móvil). */
  readonly primaryNav: readonly NavItem[] = [
    { path: '/dashboard', label: 'Aprender', short: 'Inicio', icon: Home, tone: 'brand' },
    { path: '/cursos/list', label: 'Cursos', short: 'Cursos', icon: BookOpen, tone: 'info' },
    { path: '/entrenamiento/list', label: 'Práctica', short: 'Práctica', icon: BrainCircuit, tone: 'energy' },
    { path: '/gamification/points', label: 'Progreso', short: 'Progreso', icon: Trophy, tone: 'warning' },
    { path: '/challenges/me', label: 'Desafíos', short: 'Retos', icon: Swords, tone: 'danger' },
    { path: '/mis-certificaciones', label: 'Certificados', short: 'Títulos', icon: GraduationCap, tone: 'warning' },
    { path: '/coaching/chats', label: 'Tutor IA', short: 'Tutor', icon: Sparkles, tone: 'ai' },
    { path: '/discusion', label: 'Foro', short: 'Foro', icon: MessageSquare, tone: 'info' },
  ];
  /** Pestañas inferiores en móvil: los cinco destinos de uso diario. */
  readonly bottomNav: readonly NavItem[] = this.primaryNav.filter((item) =>
    ['/dashboard', '/cursos/list', '/entrenamiento/list', '/gamification/points', '/coaching/chats'].includes(item.path)
  );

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
  /** El chat recibe el nombre visible del estudiante como saludo (mismo contrato que goToChat). */
  readonly chatQueryParams = computed(() => ({ name: this.userStore.user()?.username || 'Estudiante' }));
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
    // Un clic que retiró su propio botón del DOM (p. ej. "Marcar todas") ocurrió dentro del panel.
    if (this.showModal() && target.isConnected) {
      // Un clic dentro del panel (acciones, enlaces) no debe cerrarlo.
      const notifModal = target.closest('app-notifications-panel');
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
