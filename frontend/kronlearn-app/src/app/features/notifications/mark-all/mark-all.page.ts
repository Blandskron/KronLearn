import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { NotificationsApi } from '../notifications.api';

@Component({
  standalone: true,
  selector: 'app-mark-all',
  imports: [CommonModule],
  templateUrl: './mark-all.page.html',
  styleUrls: ['./mark-all.page.css'],
  providers: [NotificationsApi],
})
export class MarkAllPage {
  private api = inject(NotificationsApi);

  go() {
    this.api.markAll().subscribe();
  }
}
