import { ChangeDetectionStrategy, Component, DestroyRef, computed, effect, inject, signal, untracked } from '@angular/core';
import { rxResource, takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { Award, CalendarCheck, Flame, History, Lock, LucideAngularModule, Snowflake, Trophy } from 'lucide-angular';

import {
  BadgeComponent,
  BentoCardComponent,
  KlButtonComponent,
  ProgressTrackerComponent,
  StateViewComponent,
} from '../../../design-system';
import { GamificationApi, PointsTransaction, StreakStatus } from '../gamification.api';
import { ProgressStore } from '../progress.store';
import { formatDateTime, formatDay, formatSignedXp, formatXp, sourceLabel, transactionLabel } from '../xp';

const HISTORY_PAGE = 10;

export interface StudyDay {
  iso: string;
  weekday: string;
  label: string;
  studied: boolean;
  today: boolean;
}

/** Últimos 7 días en la zona horaria del usuario (la misma con la que el servidor cuenta la racha). */
export function lastSevenDays(streak: StreakStatus, now = new Date()): StudyDay[] {
  const zone = streak.timezone || 'UTC';
  const isoFmt = new Intl.DateTimeFormat('en-CA', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' });
  const weekdayFmt = new Intl.DateTimeFormat('es-CL', { timeZone: zone, weekday: 'short' });
  const longFmt = new Intl.DateTimeFormat('es-CL', { timeZone: zone, weekday: 'long', day: 'numeric', month: 'long' });
  const studied = new Set(streak.active_dates);
  const days: StudyDay[] = [];
  for (let offset = 6; offset >= 0; offset--) {
    const instant = new Date(now.getTime() - offset * 86_400_000);
    const iso = isoFmt.format(instant);
    const didStudy = studied.has(iso);
    days.push({
      iso,
      weekday: weekdayFmt.format(instant).replace('.', ''),
      label: `${longFmt.format(instant)}: ${didStudy ? 'con estudio' : 'sin estudio'}`,
      studied: didStudy,
      today: offset === 0,
    });
  }
  return days;
}

@Component({
  standalone: true,
  selector: 'app-points',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    RouterLink,
    LucideAngularModule,
    BadgeComponent,
    BentoCardComponent,
    KlButtonComponent,
    ProgressTrackerComponent,
    StateViewComponent,
  ],
  templateUrl: './points.page.html',
  styleUrls: ['./points.page.css'],
})
export class PointsPage {
  private readonly api = inject(GamificationApi);
  readonly store = inject(ProgressStore);

  readonly icons = { Award, CalendarCheck, Flame, History, Lock, Snowflake, Trophy };
  readonly formatXp = formatXp;
  readonly formatSignedXp = formatSignedXp;
  readonly sourceLabel = sourceLabel;
  readonly transactionLabel = transactionLabel;
  readonly formatDay = formatDay;
  readonly formatDateTime = formatDateTime;

  /** Racha e insignias se recargan solas cuando el saldo cambia (revision del store). */
  readonly streak = rxResource({ params: () => this.store.revision(), stream: () => this.api.streak() });
  readonly badges = rxResource({ params: () => this.store.revision(), stream: () => this.api.badges() });

  readonly history = signal<PointsTransaction[]>([]);
  readonly historyState = signal<'loading' | 'ready' | 'error'>('loading');
  readonly historyNextOffset = signal<number | null>(null);
  readonly loadingMore = signal(false);

  readonly studyDays = computed(() => (this.streak.hasValue() ? lastSevenDays(this.streak.value()) : []));
  readonly unlockedBadges = computed(() =>
    this.badges.hasValue() ? this.badges.value().items.filter((b) => b.unlocked).length : 0
  );
  readonly tierSpan = computed(() => {
    const b = this.store.balance();
    if (!b?.next_tier) return null;
    return {
      done: b.total_points - b.tier.min_points,
      total: b.next_tier.min_points - b.tier.min_points,
    };
  });

  private readonly destroyRef = inject(DestroyRef);

  constructor() {
    this.store.ensureLoaded();
    // Carga inicial y recarga del historial cada vez que el saldo cambia (nivel aprobado, duelo, etc.).
    effect(() => {
      this.store.revision();
      untracked(() => this.loadHistory(true));
    });
  }

  loadHistory(reset = false): void {
    const offset = reset ? 0 : this.historyNextOffset() ?? 0;
    if (reset) {
      this.historyState.set('loading');
    } else {
      this.loadingMore.set(true);
    }
    this.api
      .history(HISTORY_PAGE, offset)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (page) => {
          this.history.update((items) => (reset ? page.items : [...items, ...page.items]));
          this.historyNextOffset.set(page.next_offset);
          this.historyState.set('ready');
          this.loadingMore.set(false);
        },
        error: () => {
          if (reset) {
            this.historyState.set('error');
          }
          this.loadingMore.set(false);
        },
      });
  }

  retryBalance(): void {
    this.store.refresh();
  }
}
