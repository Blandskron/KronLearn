import { signal } from '@angular/core';

/**
 * Sesión del navegador en memoria (KronIAM OIDC + PKCE S256).
 * Nunca se persisten tokens en localStorage:
 * - accessToken: opaco, se envía como Bearer a los microservicios (validado vía introspección RFC 7662).
 * - idToken: JWT RS256 emitido por KronIAM (usado solo para identidad visual y logout id_token_hint).
 * - refreshToken: rotativo, se guarda en memoria y se actualiza ANTES de usar el nuevo accessToken.
 */
export type TokenPayload = {
  accessToken: string | null;
  idToken?: string | null;
  refreshToken?: string | null;
  accessExp?: number | null;
  userRef?: string | null;
  organization?: string | null;
};

/** Claves heredadas que versiones anteriores dejaban en localStorage. */
const LEGACY_KEYS = ['kronlearn.auth', 'token', 'kronlearn.user'];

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

function extractSubFromJwt(token: string | null | undefined): string | null {
  if (!token) return null;
  const parts = token.split('.');
  if (parts.length < 2) return null;
  try {
    const payload = JSON.parse(decodeBase64Url(parts[1]));
    const ref = payload.sub ?? payload.user_id ?? null;
    return ref !== null && ref !== undefined && String(ref).trim() ? String(ref) : null;
  } catch {
    return null;
  }
}

export function tokenStore() {
  const getUserRef = (): string | null => {
    const current = _state();
    if (!current) return null;
    if (current.userRef) return current.userRef;
    return extractSubFromJwt(current.idToken) ?? extractSubFromJwt(current.accessToken);
  };

  return {
    accessToken: () => _state()?.accessToken ?? null,
    idToken: () => _state()?.idToken ?? null,
    refreshToken: () => _state()?.refreshToken ?? null,
    accessExp: () => _state()?.accessExp ?? null,
    organization: () => _state()?.organization ?? null,
    getUserRef,

    set(tokens: TokenPayload) {
      _state.set(tokens);
    },

    clear() {
      _state.set({
        accessToken: null,
        idToken: null,
        refreshToken: null,
        accessExp: null,
        userRef: null,
        organization: null,
      });
      purgeLegacy();
    },
  };
}
