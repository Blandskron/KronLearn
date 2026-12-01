import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { NotificationsApi } from '../notifications.api';

@Component({
  standalone: true,
  selector: 'app-inbox',
  imports: [CommonModule],
  templateUrl: './inbox.page.html',
  styleUrls: ['./inbox.page.css'],
  providers: [NotificationsApi],
})
export class InboxPage {
  private api = inject(NotificationsApi);
  data = signal<any[]>([]);

  refresh() {
    this.api.mine().subscribe((d: any) => this.data.set(d?.items || d || []));
  }

  markAll() {
    this.api.markAll().subscribe(() => this.refresh());
  }

  mark(id: number) {
    this.api.markOne(id).subscribe(() => this.refresh());
  }

  constructor() {
    this.refresh();
  }
}
