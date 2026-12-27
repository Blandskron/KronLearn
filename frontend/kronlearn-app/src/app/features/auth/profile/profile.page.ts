import { ChangeDetectionStrategy, Component, inject, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { UserStore } from '../../../core/state/user.store';
import { MeResponse } from '../models';

@Component({
  standalone: true,
  selector: 'app-profile',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './profile.page.html',
  styleUrls: ['./profile.page.css'],
  imports: [CommonModule],
})
export class ProfilePage implements OnInit {
  private readonly userStore = inject(UserStore);

  readonly loading = signal(true);
  readonly profile = signal<MeResponse | null>(null);

  ngOnInit(): void {
    this.profile.set(this.userStore.user());
    this.loading.set(false);
  }
}
