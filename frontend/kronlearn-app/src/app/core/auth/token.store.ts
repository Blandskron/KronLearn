import { signal } from '@angular/core';

/**
 * Sesión del navegador. Solo el access token (corto) vive aquí, en memoria: nunca en localStorage.
 * El refresh token existe únicamente en la cookie HttpOnly `kl_refresh` del servicio de auth, así que
 * un XSS no puede robar una sesión de larga duración; tras un F5 la sesión se recupera con POST /auth/refresh/.
 */
export type TokenPayload = {
  accessToken: string | null;
  accessExp?: number | null;
};

/** Claves que versiones anteriores dejaban en localStorage con tokens. */
const LEGACY_KEYS = ['kronlearn.auth', 'token'];

function purgeLegacy(): void {
  if (typeof localStorage === 'undefined') return;
  for (const key of LEGACY_KEYS) localStorage.removeItem(key);
}

purgeLegacy();
const _state = signal<TokenPayload | null>(null);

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
    accessExp: () => _state()?.accessExp ?? null,
    getUserRef,

    set(tokens: TokenPayload) {
      _state.set(tokens);
    },

    clear() {
      _state.set({ accessToken: null, accessExp: null });
      purgeLegacy();
    },
  };
}
