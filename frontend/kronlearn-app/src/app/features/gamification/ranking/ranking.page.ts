import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { GamificationApi, RankingEntry } from '../gamification.api';
import { LoaderComponent } from '../../../shared/components/loader.component';

@Component({
  standalone: true,
  selector: 'app-ranking',
  imports: [CommonModule, LoaderComponent],
  templateUrl: './ranking.page.html',
  styleUrls: ['./ranking.page.css'],
  providers: [GamificationApi],
})
export class RankingPage {
  private api = inject(GamificationApi);

  loading = signal(true);
  top10 = signal<RankingEntry[]>([]);
  myPosition = signal<RankingEntry | null>(null);

  constructor() {
    this.api.getRanking().subscribe({
      next: (data: RankingEntry[]) => {
        this.top10.set(data.slice(0, 10));
        this.myPosition.set(data.find((u) => u.isMe) ?? null);
      },
      error: () => {
        this.top10.set([]);
        this.myPosition.set(null);
      },
      complete: () => this.loading.set(false),
    });
  }
}
