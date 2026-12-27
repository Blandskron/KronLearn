import { Injectable, signal, computed } from '@angular/core';
import { User } from '../../features/auth/models';

const USER_STORAGE_KEY = 'kronlearn.user';

function loadStoredUser(): User | null {
  // Privacy by Default: no persistir PII de usuario en localStorage
  if (typeof localStorage !== 'undefined') {
    localStorage.removeItem(USER_STORAGE_KEY);
  }
  return null;
}

@Injectable({ providedIn: 'root' })
export class UserStore {
  private readonly _user = signal<User | null>(loadStoredUser());

  readonly user = computed(() => this._user());
  readonly isLoggedIn = computed(() => !!this._user());
  readonly isAdmin = computed(() =>
    (this._user()?.groups ?? []).some((g) => {
      const role = g.trim().toLowerCase();
      return role === 'admin' || role === 'curriculum:admin';
    })
  );
  readonly organization = computed(() => this._user()?.organization ?? null);
  /** Puede escribir en el catálogo de cursos (instructores y administradores; Ciclo 5 de learning-paths). */
  readonly isAuthor = computed(
    () =>
      this.isAdmin() ||
      (this._user()?.groups ?? []).some((g) => g.trim().toLowerCase() === 'instructor')
  );

  setUser(u: User | null) {
    this._user.set(u);
    if (typeof localStorage !== 'undefined') {
      localStorage.removeItem(USER_STORAGE_KEY);
    }
  }

  clear() {
    this.setUser(null);
  }

  groups() {
    return this._user()?.groups ?? [];
  }
}
