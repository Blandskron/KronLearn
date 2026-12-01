import { signal } from '@angular/core';

export type TokenPayload = {
  accessToken: string | null;
  refreshToken: string | null;
  accessExp?: number | null;
  refreshExp?: number | null;
};

const LS_KEY = 'kronlearn.auth';

function load(): TokenPayload | null {
  if (typeof window === 'undefined') return null;
  try {
    return JSON.parse(localStorage.getItem(LS_KEY) || 'null');
  } catch {
    return null;
  }
}

function persist(state: TokenPayload | null) {
  if (typeof window === 'undefined') return;
  if (state) {
    localStorage.setItem(LS_KEY, JSON.stringify(state));
  } else {
    localStorage.removeItem(LS_KEY);
  }
}

const _state = signal<TokenPayload | null>(load());

export function tokenStore() {
  const getUserRef = (): string | null => {
    const token = _state()?.accessToken;
    if (!token) return null;
    try {
      const payload = JSON.parse(atob(token.split('.')[1]));
      return payload.sub || payload.user_id || null;
    } catch {
      return null;
    }
  };

  return {
    accessToken: () => _state()?.accessToken ?? null,
    refreshToken: () => _state()?.refreshToken ?? null,
    accessExp: () => _state()?.accessExp ?? null,
    refreshExp: () => _state()?.refreshExp ?? null,
    getUserRef,

    set(tokens: TokenPayload) {
      _state.set(tokens);
      persist(tokens);
    },

    clear() {
      _state.set({
        accessToken: null,
        refreshToken: null,
        accessExp: null,
        refreshExp: null,
      });
      persist(null);
    },
  };
}
