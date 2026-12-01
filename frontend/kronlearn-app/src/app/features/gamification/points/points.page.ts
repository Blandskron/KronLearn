import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { GamificationApi, MyPoints } from '../gamification.api';
import { LoaderComponent } from '../../../shared/components/loader.component';

@Component({
  standalone: true,
  selector: 'app-points',
  imports: [CommonModule, LoaderComponent],
  templateUrl: './points.page.html',
  styleUrls: ['./points.page.css'],
  providers: [GamificationApi],
})
export class PointsPage {
  private api = inject(GamificationApi);

  loading = signal(true);
  points = signal<MyPoints | null>(null);

  constructor() {
    this.api.points().subscribe({
      next: (data: MyPoints) => this.points.set(data),
      error: () => this.points.set({ user_ref: 'me', total_points: 0 }),
      complete: () => this.loading.set(false),
    });
  }
}
