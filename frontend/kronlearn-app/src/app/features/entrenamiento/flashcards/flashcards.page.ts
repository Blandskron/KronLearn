import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { BadgeComponent, BentoCardComponent, StateViewComponent } from '../../../design-system';
import { SafeStorageService } from '../../../core/platform/safe-storage.service';
import { EntrenamientoApi, Palabra } from '../entrenamiento.api';

interface FlashcardState extends Palabra {
  id: string;
  termId?: string;
  repetitions: number;
  intervalDays: number;
  easeFactor: number;
  nextReviewAt: number;
}

const SM2_STORAGE_KEY = 'kronlearn.sm2.cards';

export function applySm2(card: FlashcardState, quality: 1 | 3 | 5): FlashcardState {
  let { repetitions, intervalDays, easeFactor } = card;
  if (quality < 3) {
    repetitions = 0;
    intervalDays = 1;
  } else {
    if (repetitions === 0) intervalDays = 1;
    else if (repetitions === 1) intervalDays = 6;
    else intervalDays = Math.round(intervalDays * easeFactor);
    repetitions += 1;
  }
  easeFactor = Math.max(1.3, easeFactor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)));
  const nextReviewAt = Date.now() + intervalDays * 86_400_000;
  return { ...card, repetitions, intervalDays, easeFactor, nextReviewAt };
}

@Component({
  selector: 'app-flashcards-page',
  standalone: true,
  imports: [RouterLink, BentoCardComponent, BadgeComponent, StateViewComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <main class="kl-flashcards">
      <header class="kl-fc-header">
        <div>
          <h1>Repaso Espaciado (SM-2)</h1>
          <p class="kl-fc-sub">Refuerza conceptos clave justo antes de olvidarlos. Tu progreso se sincroniza en la nube.</p>
        </div>
        <a routerLink="/entrenamiento/list" class="btn btn-secondary">Volver al glosario</a>
      </header>

      @if (loading()) {
        <kl-state-view state="loading" />
      } @else if (errorMsg()) {
        <kl-state-view state="error" [message]="errorMsg()" (retry)="loadCards()" />
      } @else if (cards().length === 0) {
        <kl-state-view
          state="empty"
          title="Sin tarjetas disponibles"
          message="Crea un curso personalizado o agrega términos al glosario para iniciar tu repaso espaciado."
        />
      } @else if (!currentCard()) {
        <kl-bento-card title="¡Sesión completada!" subtitle="No tienes tarjetas pendientes por ahora.">
          <p>Todas tus tarjetas están programadas para su próximo intervalo óptimo.</p>
          <button type="button" class="btn btn-primary" (click)="reviewAll()">Repasar todas igualmente</button>
        </kl-bento-card>
      } @else {
        @if (currentCard(); as card) {
          <kl-bento-card [title]="card.palabra" [subtitle]="card.competencia">
            <div card-actions>
              <kl-badge tone="cyan">Intervalo: {{ card.intervalDays }}d · {{ dueCards().length }} pendientes</kl-badge>
            </div>

            @if (!revealed()) {
              <p class="kl-fc-prompt">Intenta recordar la definición antes de revelar la respuesta.</p>
              <button type="button" class="btn btn-primary" (click)="revealed.set(true)">Mostrar respuesta</button>
            } @else {
              <p class="kl-fc-answer" aria-live="polite">{{ card.significado }}</p>
              <div class="kl-fc-ratings" role="group" aria-label="Califica tu recuerdo">
                <button type="button" class="btn btn-secondary" [disabled]="saving()" (click)="rate(1)">Difícil (1d)</button>
                <button type="button" class="btn btn-primary" [disabled]="saving()" (click)="rate(3)">Bien</button>
                <button type="button" class="btn btn-primary" [disabled]="saving()" (click)="rate(5)">Fácil</button>
              </div>
            }
          </kl-bento-card>
        }
      }
    </main>
  `,
  styles: [`
    .kl-flashcards { max-width: 780px; margin: 0 auto; padding: 24px; display: grid; gap: 20px; }
    .kl-fc-header { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
    .kl-fc-sub { margin: 4px 0 0; color: var(--text-secondary, var(--text-muted)); }
    .kl-fc-prompt, .kl-fc-answer { font-size: 1.05rem; margin: 12px 0 18px; }
    .kl-fc-ratings { display: flex; gap: 10px; flex-wrap: wrap; }
  `],
})
export class FlashcardsPage implements OnInit {
  private readonly api = inject(EntrenamientoApi);
  private readonly storage = inject(SafeStorageService);

  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly errorMsg = signal('');
  readonly revealed = signal(false);
  readonly cards = signal<FlashcardState[]>([]);
  readonly forceAll = signal(false);

  readonly dueCards = computed(() => {
    const now = Date.now();
    return this.forceAll() ? this.cards() : this.cards().filter((c) => c.nextReviewAt <= now);
  });

  readonly currentCard = computed(() => this.dueCards()[0] ?? null);

  ngOnInit(): void {
    void this.loadCards();
  }

  async loadCards(): Promise<void> {
    this.loading.set(true);
    this.errorMsg.set('');
    try {
      const serverCards = await this.api.getFlashcards(false);
      const mapped: FlashcardState[] = serverCards.map((sc) => ({
        id: sc.term_id,
        termId: sc.term_id,
        competencia: sc.topic,
        palabra: sc.term,
        significado: sc.definition,
        repetitions: sc.repetitions,
        intervalDays: sc.interval_days,
        easeFactor: sc.ease_factor,
        nextReviewAt: sc.is_due ? 0 : new Date(sc.next_review_at).getTime(),
      }));
      this.cards.set(mapped);
      this.persistCards();
    } catch {
      try {
        const tree = await this.api.getCompetencias();
        const stored = this.storage.getJson<Record<string, FlashcardState>>(SM2_STORAGE_KEY) ?? {};
        const merged: FlashcardState[] = [];
        for (const comp of tree) {
          for (const p of comp.palabras || []) {
            const id = p.id || `${comp.competencia}::${p.palabra}`;
            const prev = stored[id];
            merged.push(
              prev ?? {
                ...p,
                competencia: comp.competencia,
                id,
                termId: p.id,
                repetitions: 0,
                intervalDays: 0,
                easeFactor: 2.5,
                nextReviewAt: 0,
              }
            );
          }
        }
        this.cards.set(merged);
      } catch {
        this.errorMsg.set('No pudimos cargar las tarjetas de repaso.');
      }
    } finally {
      this.loading.set(false);
    }
  }

  async rate(quality: 1 | 3 | 5): Promise<void> {
    const card = this.currentCard();
    if (!card) return;
    this.saving.set(true);
    let updated = applySm2(card, quality);
    try {
      if (card.termId) {
        const serverUpdated = await this.api.reviewFlashcard(card.termId, quality);
        updated = {
          ...card,
          repetitions: serverUpdated.repetitions,
          intervalDays: serverUpdated.interval_days,
          easeFactor: serverUpdated.ease_factor,
          nextReviewAt: new Date(serverUpdated.next_review_at).getTime(),
        };
      }
    } catch {
      // Fallback local SM-2 ya calculado
    } finally {
      this.cards.update((list) => list.map((c) => (c.id === updated.id ? updated : c)));
      this.persistCards();
      this.revealed.set(false);
      this.saving.set(false);
    }
  }

  reviewAll(): void {
    this.forceAll.set(true);
    this.revealed.set(false);
  }

  private persistCards(): void {
    const map: Record<string, FlashcardState> = {};
    for (const c of this.cards()) map[c.id] = c;
    this.storage.setJson(SM2_STORAGE_KEY, map);
  }
}
