import { Injectable, signal, computed } from '@angular/core';
import { User } from '../../features/auth/models';

const USER_STORAGE_KEY = 'kronlearn.user';

function loadStoredUser(): User | null {
  try {
    if (typeof localStorage === 'undefined') return null;
    const raw = localStorage.getItem(USER_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

@Injectable({ providedIn: 'root' })
export class UserStore {
  private readonly _user = signal<User | null>(loadStoredUser());

  readonly user = computed(() => this._user());
  readonly isLoggedIn = computed(() => !!this._user());
  readonly isAdmin = computed(() => this._user()?.groups?.includes('admin') ?? false);

  setUser(u: User | null) {
    this._user.set(u);
    try {
      if (typeof localStorage !== 'undefined') {
        if (u) {
          localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(u));
        } else {
          localStorage.removeItem(USER_STORAGE_KEY);
        }
      }
    } catch {
      // ignore storage quota errors
    }
  }

  clear() {
    this.setUser(null);
  }

  groups() {
    return this._user()?.groups ?? [];
  }
}
