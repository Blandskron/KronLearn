import { Component, inject, signal, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { AuthApi } from '../auth.api';
import { UserStore } from '../../../core/state/user.store';
import { MeResponse } from '../models';


@Component({
  standalone: true,
  selector: 'app-profile',
  templateUrl: './profile.page.html',
  styleUrls: ['./profile.page.css'],
  imports: [CommonModule],
  providers: [AuthApi],
})
export class ProfilePage implements OnInit {
  private api = inject(AuthApi);
  private userStore = inject(UserStore);

  loading = signal(true);
  profile = signal<MeResponse | null>(null);

  ngOnInit() {
    this.api.me().subscribe({
      next: (data: MeResponse) => {
        this.profile.set(data);

        // Guardamos en UserStore
        this.userStore.setUser({
          id: data.id,
          username: data.username,
          email: data.email,
          is_active: data.is_active,
          groups: data.groups,
        });

        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }
}
