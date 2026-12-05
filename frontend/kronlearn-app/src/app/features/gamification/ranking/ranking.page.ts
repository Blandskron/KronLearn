import { ChangeDetectionStrategy, Component, ElementRef, computed, inject, signal, viewChildren } from '@angular/core';
import { rxResource } from '@angular/core/rxjs-interop';
import { NgTemplateOutlet } from '@angular/common';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';
import { LucideAngularModule, Medal, Swords, Trophy } from 'lucide-angular';

import { BentoCardComponent, StateViewComponent } from '../../../design-system';
import { ChallengesApi } from '../../challenges/challenges.api';
import { GamificationApi, RankingEntry } from '../gamification.api';
import { formatXp } from '../xp';

export type LeaderboardTab = 'global' | 'league';

export const TOP_SIZE = 10;

const PODIUM_LABELS: Record<number, string> = { 1: 'Primer lugar', 2: 'Segundo lugar', 3: 'Tercer lugar' };

export interface GlobalBoard {
  top: RankingEntry[];
  /** Tu fila cuando estás fuera del top visible; `null` si ya apareces en él. */
  meOutside: RankingEntry | null;
}

/** Une el top con la posición propia sin duplicar la fila si ya está visible. */
export function buildGlobalBoard(top: RankingEntry[], me: RankingEntry): GlobalBoard {
  return { top, meOutside: top.some((row) => row.isMe) || me.hidden ? null : me };
}

@Component({
  standalone: true,
  selector: 'app-ranking',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [NgTemplateOutlet, RouterLink, LucideAngularModule, BentoCardComponent, StateViewComponent],
  templateUrl: './ranking.page.html',
  styleUrls: ['./ranking.page.css'],
})
export class RankingPage {
  private readonly api = inject(GamificationApi);
  private readonly challengesApi = inject(ChallengesApi);

  readonly icons = { Medal, Swords, Trophy };
  readonly tabs: { id: LeaderboardTab; label: string }[] = [
    { id: 'global', label: 'Global' },
    { id: 'league', label: 'Liga semanal' },
  ];
  readonly formatXp = formatXp;
  readonly numberFormat = new Intl.NumberFormat('es-CL');

  readonly tab = signal<LeaderboardTab>('global');
  private readonly tabButtons = viewChildren<ElementRef<HTMLButtonElement>>('tabButton');

  readonly global = rxResource({
    stream: () => forkJoin({ top: this.api.getRanking(TOP_SIZE), me: this.api.myRanking() }),
  });
  readonly board = computed<GlobalBoard | null>(() =>
    this.global.hasValue() ? buildGlobalBoard(this.global.value().top, this.global.value().me) : null
  );
  /** Te ocultaste del leaderboard (la API igual devuelve tu posición, solo visible para ti). */
  readonly mineHidden = computed(() => this.global.hasValue() && this.global.value().me.hidden);

  /** La liga se pide solo al abrir su pestaña (params undefined = recurso inactivo). */
  readonly league = rxResource({
    params: () => (this.tab() === 'league' ? true : undefined),
    stream: () => this.challengesApi.weeklyLeague(20),
  });

  podiumLabel(position: number): string | null {
    return PODIUM_LABELS[position] ?? null;
  }

  select(tab: LeaderboardTab): void {
    this.tab.set(tab);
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
}
