import { ChangeDetectionStrategy, Component, DestroyRef, ElementRef, computed, effect, inject, signal, untracked, viewChildren } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { CheckCheck, LucideAngularModule } from 'lucide-angular';

import { KlButtonComponent, StateViewComponent } from '../../../design-system';
import { Notification } from '../models';
import { NotificationsApi } from '../notifications.api';
import { NotificationsLoadState, NotificationsStore } from '../notifications.store';
import {
  absoluteTime,
  groupByDay,
  notificationAction,
  notificationIcon,
  notificationText,
  relativeTime,
} from '../presentation';

export type InboxTab = 'all' | 'unread';
export const INBOX_PAGE_SIZE = 20;

/**
 * Bandeja completa: todas o solo no leídas, agrupadas por día, con paginación incremental.
 * El marcado pasa por `NotificationsStore` (contador de la campana al día) y es optimista también aquí.
 */
@Component({
  standalone: true,
  selector: 'app-inbox',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, LucideAngularModule, KlButtonComponent, StateViewComponent],
  templateUrl: './inbox.page.html',
  styleUrls: ['./inbox.page.css'],
})
export class InboxPage {
  private readonly api = inject(NotificationsApi);
  readonly store = inject(NotificationsStore);
  private readonly destroyRef = inject(DestroyRef);

  readonly icons = { CheckCheck };
  readonly text = notificationText;
  readonly icon = notificationIcon;
  readonly action = notificationAction;
  readonly when = relativeTime;
  readonly whenFull = absoluteTime;

  readonly tabs: { id: InboxTab; label: string }[] = [
    { id: 'all', label: 'Todas' },
    { id: 'unread', label: 'No leídas' },
  ];
  readonly tab = signal<InboxTab>('all');
  private readonly tabButtons = viewChildren<ElementRef<HTMLButtonElement>>('tabButton');

  readonly items = signal<Notification[]>([]);
  readonly total = signal(0);
  readonly state = signal<NotificationsLoadState>('idle');
  readonly loadingMore = signal(false);
  private readonly now = signal(new Date());

  readonly groups = computed(() => groupByDay(this.items(), this.now()));
  readonly hasMore = computed(() => this.items().length < this.total());
  readonly unread = computed(() => this.store.unreadCount() ?? this.items().filter((n) => !n.is_read).length);

  constructor() {
    this.store.start();
    this.load();
    // Avisos nuevos mientras la bandeja está abierta: recarga la primera página.
    const arrivalsAtOpen = this.store.arrivals();
    effect(() => {
      if (this.store.arrivals() > arrivalsAtOpen) untracked(() => this.load());
    });
  }

  load(): void {
    this.state.set('loading');
    this.now.set(new Date());
    this.api
      .mine({ limit: INBOX_PAGE_SIZE, offset: 0, onlyUnread: this.tab() === 'unread' })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (page) => {
          this.items.set(page.items);
          this.total.set(page.total);
          this.state.set('ready');
        },
        error: () => this.state.set('error'),
      });
  }

  loadMore(): void {
    if (this.loadingMore() || !this.hasMore()) return;
    this.loadingMore.set(true);
    this.api
      .mine({ limit: INBOX_PAGE_SIZE, offset: this.items().length, onlyUnread: this.tab() === 'unread' })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (page) => {
          const known = new Set(this.items().map((n) => n.id));
          this.items.update((items) => [...items, ...page.items.filter((n) => !known.has(n.id))]);
          this.total.set(page.total);
          this.loadingMore.set(false);
        },
        error: () => this.loadingMore.set(false),
      });
  }

  select(tab: InboxTab): void {
    if (this.tab() === tab) return;
    this.tab.set(tab);
    this.load();
  }

  /** Patrón de pestañas WAI-ARIA: flechas, Inicio y Fin mueven y activan la pestaña. */
  onTabKeydown(event: KeyboardEvent, index: number): void {
    const last = this.tabs.length - 1;
    const target =
      event.key === 'ArrowRight' ? (index === last ? 0 : index + 1)
      : event.key === 'ArrowLeft' ? (index === 0 ? last : index - 1)
      : event.key === 'Home' ? 0
      : event.key === 'End' ? last
      : null;
    if (target === null) return;
    event.preventDefault();
    this.select(this.tabs[target].id);
    this.tabButtons()[target]?.nativeElement.focus();
  }

  markRead(n: Notification): void {
    if (n.is_read) return;
    this.replace({ ...n, is_read: true, read_at: new Date().toISOString() });
    this.store.markRead(n).subscribe({ next: (saved) => this.replace(saved), error: () => this.replace(n) });
  }

  markAll(): void {
    const previous = this.items();
    const readAt = new Date().toISOString();
    this.items.set(previous.map((n) => (n.is_read ? n : { ...n, is_read: true, read_at: readAt })));
    this.store.markAllRead().subscribe({ error: () => this.items.set(previous) });
  }

  private replace(updated: Notification): void {
    this.items.update((items) => items.map((n) => (n.id === updated.id ? updated : n)));
  }
}
