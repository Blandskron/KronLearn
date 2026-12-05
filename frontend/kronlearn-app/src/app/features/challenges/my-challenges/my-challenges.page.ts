import {
  ChangeDetectionStrategy,
  Component,
  computed,
  DestroyRef,
  inject,
  OnInit,
  signal,
} from '@angular/core';
import { DatePipe } from '@angular/common';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { UserStore } from '../../../core/state/user.store';
import { BadgeComponent, BadgeTone } from '../../../design-system';
import { ToastService } from '../../../shared/services/toast.service';
import { AppEventsService } from '../../../core/state/app-events.service';
import {
  AvailableChallengesOut,
  ChallengeDuelScoreOut,
  ChallengeOut,
  ChallengesApi,
  ChallengeStatus,
  WeeklyLeagueEntryOut,
} from '../challenges.api';

export type ChallengesTab = 'all' | 'received' | 'sent' | 'completed' | 'league';

@Component({
  standalone: true,
  selector: 'app-my-challenges',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [DatePipe, FormsModule, RouterLink, BadgeComponent],
  templateUrl: './my-challenges.page.html',
  styleUrls: ['./my-challenges.page.css'],
})
export class MyChallengesPage implements OnInit {
  private readonly api = inject(ChallengesApi);
  private readonly toast = inject(ToastService);
  private readonly events = inject(AppEventsService);
  private readonly userStore = inject(UserStore);
  private readonly destroyRef = inject(DestroyRef);

  readonly activeTab = signal<ChallengesTab>('all');
  readonly challenges = signal<ChallengeOut[]>([]);
  readonly available = signal<AvailableChallengesOut | null>(null);
  readonly league = signal<WeeklyLeagueEntryOut[]>([]);

  readonly loading = signal(false);
  readonly leagueLoading = signal(false);
  readonly sending = signal(false);
  readonly busyChallengeId = signal<string | null>(null);
  readonly errorMsg = signal('');
  readonly leagueError = signal('');

  // Confirmación inline antes de rechazar o cancelar
  readonly pendingAction = signal<{ id: string; status: 'rejected' | 'cancelled' } | null>(null);

  // Registro de puntaje de duelo 1v1
  readonly scoringChallengeId = signal<string | null>(null);
  readonly scoreCorrect = signal<number>(4);
  readonly scoreTotal = signal<number>(5);
  readonly lastDuelResult = signal<ChallengeDuelScoreOut | null>(null);

  // Formulario de nuevo desafío
  readonly showNewForm = signal(false);
  readonly challengedRef = signal('');
  readonly topic = signal('');
  readonly selectedCourseId = signal('');
  readonly message = signal('');

  readonly filteredChallenges = computed(() => {
    const tab = this.activeTab();
    const list = this.challenges();
    if (tab === 'received') {
      return list.filter((c) => this.isChallenged(c));
    }
    if (tab === 'sent') {
      return list.filter((c) => this.isChallenger(c));
    }
    if (tab === 'completed') {
      return list.filter((c) => c.status === 'completed');
    }
    return list;
  });

  readonly receivedPendingCount = computed(
    () => this.challenges().filter((c) => this.isChallenged(c) && c.status === 'sent').length
  );

  ngOnInit(): void {
    this.loadChallenges();
    this.loadAvailable();
  }

  selectTab(tab: ChallengesTab): void {
    this.activeTab.set(tab);
    if (tab === 'league' && this.league().length === 0 && !this.leagueLoading()) {
      this.loadWeeklyLeague();
    }
  }

  isCurrentUser(ref: string): boolean {
    const u = this.userStore.user();
    if (!u || !ref) return false;
    return ref === String(u.id) || ref === u.username || ref === u.email;
  }

  isChallenger(ch: ChallengeOut): boolean {
    return this.isCurrentUser(ch.challenger_ref);
  }

  isChallenged(ch: ChallengeOut): boolean {
    return this.isCurrentUser(ch.challenged_ref);
  }

  statusLabel(status: ChallengeStatus): string {
    const labels: Record<ChallengeStatus, string> = {
      sent: 'Pendiente',
      accepted: 'En curso',
      rejected: 'Rechazado',
      cancelled: 'Cancelado',
      completed: 'Completado',
    };
    return labels[status] ?? status;
  }

  statusTone(status: ChallengeStatus): BadgeTone {
    switch (status) {
      case 'completed':
        return 'emerald';
      case 'accepted':
        return 'indigo';
      case 'sent':
        return 'gold';
      case 'rejected':
      case 'cancelled':
        return 'danger';
      default:
        return 'neutral';
    }
  }

  loadChallenges(): void {
    this.loading.set(true);
    this.errorMsg.set('');
    this.api
      .mine({ limit: 50 })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (res) => {
          this.challenges.set(res ?? []);
          this.loading.set(false);
        },
        error: (err) => {
          const detail = err?.error?.detail || 'No se pudieron cargar tus desafíos.';
          this.errorMsg.set(detail);
          this.loading.set(false);
        },
      });
  }

  loadAvailable(): void {
    this.api
      .available()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (res) => {
          this.available.set(res);
          if (!this.topic().trim() && res?.topic) {
            this.topic.set(res.topic);
          }
        },
        error: () => {
          // Degradación silenciosa controlada: el usuario aún puede escribir cualquier tema
        },
      });
  }

  loadWeeklyLeague(): void {
    this.leagueLoading.set(true);
    this.leagueError.set('');
    this.api
      .weeklyLeague(20)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (rows) => {
          this.league.set(rows ?? []);
          this.leagueLoading.set(false);
        },
        error: (err) => {
          this.leagueError.set(err?.error?.detail || 'No se pudo cargar la liga semanal.');
          this.leagueLoading.set(false);
        },
      });
  }

  toggleNewForm(): void {
    this.showNewForm.update((v) => !v);
  }

  sendChallenge(): void {
    const target = this.challengedRef().trim();
    const cleanTopic = this.topic().trim();
    if (!target) {
      this.toast.error('Ingresa el identificador del usuario a desafiar.');
      return;
    }
    if (cleanTopic.length < 2) {
      this.toast.error('Ingresa una temática de al menos 2 caracteres.');
      return;
    }

    this.sending.set(true);
    this.api
      .send({
        challenged_ref: target,
        topic: cleanTopic,
        course_id: this.selectedCourseId() || null,
        message: this.message().trim() || null,
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.toast.success('Desafío enviado correctamente.');
          this.sending.set(false);
          this.challengedRef.set('');
          this.message.set('');
          this.selectedCourseId.set('');
          this.showNewForm.set(false);
          this.loadChallenges();
        },
        error: (err) => {
          this.toast.error(err?.error?.detail || 'No se pudo enviar el desafío.');
          this.sending.set(false);
        },
      });
  }

  accept(id: string): void {
    this.updateStatus(id, 'accepted', 'Desafío aceptado. ¡A competir!');
  }

  requestConfirm(id: string, status: 'rejected' | 'cancelled'): void {
    this.pendingAction.set({ id, status });
  }

  cancelConfirm(): void {
    this.pendingAction.set(null);
  }

  confirmPendingAction(): void {
    const action = this.pendingAction();
    if (!action) return;
    this.pendingAction.set(null);
    const msg = action.status === 'rejected' ? 'Desafío rechazado.' : 'Desafío cancelado.';
    this.updateStatus(action.id, action.status, msg);
  }

  private updateStatus(id: string, status: ChallengeStatus, successMsg: string): void {
    this.busyChallengeId.set(id);
    this.api
      .updateStatus(id, status)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.toast.success(successMsg);
          this.busyChallengeId.set(null);
          this.loadChallenges();
        },
        error: (err) => {
          this.toast.error(err?.error?.detail || 'No se pudo actualizar el estado del desafío.');
          this.busyChallengeId.set(null);
        },
      });
  }

  openScoreForm(id: string): void {
    this.scoringChallengeId.set(id);
    this.scoreCorrect.set(4);
    this.scoreTotal.set(5);
    this.lastDuelResult.set(null);
  }

  closeScoreForm(): void {
    this.scoringChallengeId.set(null);
  }

  submitScore(id: string): void {
    const total = Math.max(1, Math.min(100, Number(this.scoreTotal()) || 1));
    const correct = Math.max(0, Math.min(total, Number(this.scoreCorrect()) || 0));

    this.busyChallengeId.set(id);
    this.api
      .submitScore(id, { correct_answers: correct, total_questions: total })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (res) => {
          this.lastDuelResult.set(res);
          this.scoringChallengeId.set(null);
          this.busyChallengeId.set(null);
          if (res.status === 'completed') {
            // Duelo cerrado: gamificación otorgó XP a ambos participantes.
            this.events.emitPointsRefresh();
            this.toast.success(
              res.is_tie
                ? 'Duelo completado: empate exacto.'
                : 'Duelo completado y resultados registrados.'
            );
          } else {
            this.toast.success('Puntaje registrado. Esperando a tu oponente.');
          }
          this.loadChallenges();
          this.loadWeeklyLeague();
        },
        error: (err) => {
          this.toast.error(err?.error?.detail || 'No se pudo registrar el puntaje.');
          this.busyChallengeId.set(null);
        },
      });
  }

  duelScoreEntries(result: ChallengeDuelScoreOut): { handle: string; score: number }[] {
    return Object.entries(result.scores).map(([handle, score]) => ({ handle, score }));
  }
}
