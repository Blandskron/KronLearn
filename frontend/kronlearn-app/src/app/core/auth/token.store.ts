import { signal } from '@angular/core';

export type TokenPayload = {
  accessToken: string | null;
  refreshToken: string | null;
  accessExp?: number | null;
  refreshExp?: number | null;
};

const LS_KEY = 'kronlearn.auth';

function load(): TokenPayload | null {
  // Privacy by Default: no persistir JWT en localStorage (sesión en memoria + cookies HttpOnly)
  if (typeof window !== 'undefined') {
    localStorage.removeItem(LS_KEY);
  }
  return null;
}

function persist(_state: TokenPayload | null) {
  if (typeof window !== 'undefined') {
    localStorage.removeItem(LS_KEY);
  }
}

const _state = signal<TokenPayload | null>(load());

function decodeBase64Url(segment: string): string {
  const base64 = segment.replace(/-/g, '+').replace(/_/g, '/');
  const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=');
  return atob(padded);
}

export function tokenStore() {
  const getUserRef = (): string | null => {
    const token = _state()?.accessToken;
    if (!token) return null;
    try {
      const parts = token.split('.');
      if (parts.length < 2) return null;
      const payload = JSON.parse(decodeBase64Url(parts[1]));
      const ref = payload.sub ?? payload.user_id ?? null;
      return ref !== null && ref !== undefined ? String(ref) : null;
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
