import { isPlatformBrowser } from '@angular/common';
import { inject, Injectable, PLATFORM_ID } from '@angular/core';
import { environment } from '../../../environments/environment';
import { User } from '../../features/auth/models';
import { UserStore } from '../state/user.store';
import { tokenStore } from './token.store';

export interface KroniamRuntimeConfig {
  issuer: string;
  clientId: string;
  resource: string;
  redirectUri: string;
  postLogoutRedirectUri: string;
}

export interface OidcMetadata {
  issuer: string;
  authorization_endpoint: string;
  token_endpoint: string;
  end_session_endpoint?: string;
  userinfo_endpoint?: string;
  prompt_values_supported?: string[];
}

interface PendingOidcFlow {
  verifier: string;
  state: string;
  nonce: string;
  returnUrl: string;
  silent?: boolean;
}

interface IdTokenClaims {
  iss?: string;
  aud?: string | string[];
  sub?: string;
  name?: string;
  email?: string;
  email_verified?: boolean;
  organization?: string;
  roles?: string[];
  nonce?: string;
  exp?: number;
}

export class OidcInteractionRequiredError extends Error {
  constructor(public readonly code: string) {
    super(`Se requiere interacción del usuario (${code}).`);
    this.name = 'OidcInteractionRequiredError';
  }
}

const PENDING_STORAGE_KEY = 'kronlearn.oidc.pending';
/** Bandera booleana no sensible (sin tokens ni PII) para restaurar sesión tras F5 con prompt=none. */
const ACTIVE_SESSION_MARKER_KEY = 'kronlearn.oidc.session_active';

function base64url(bytes: ArrayBuffer | Uint8Array): string {
  const arr = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  let binary = '';
  for (let i = 0; i < arr.length; i++) {
    binary += String.fromCharCode(arr[i]);
  }
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function randomBase64url(byteLength = 32): string {
  const bytes = new Uint8Array(byteLength);
  crypto.getRandomValues(bytes);
  return base64url(bytes);
}

function decodeJwtPayload<T>(token: string): T {
  const parts = token.split('.');
  if (parts.length < 2) {
    throw new Error('ID token inválido.');
  }
  const b64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
  const padded = b64.padEnd(b64.length + ((4 - (b64.length % 4)) % 4), '=');
  const raw = atob(padded);
  const bytes = Uint8Array.from(raw, (c) => c.charCodeAt(0));
  return JSON.parse(new TextDecoder().decode(bytes)) as T;
}

function audienceIncludes(aud: string | string[] | undefined, clientId: string): boolean {
  if (!aud || !clientId) return true;
  return Array.isArray(aud) ? aud.includes(clientId) : aud === clientId;
}

@Injectable({ providedIn: 'root' })
export class KroniamService {
  private readonly platformId = inject(PLATFORM_ID);
  private readonly userStore = inject(UserStore);
  private readonly store = tokenStore();

  private configPromise: Promise<KroniamRuntimeConfig> | null = null;
  private metadataCache: { issuer: string; data: OidcMetadata } | null = null;

  /** Redirige el navegador (aislado como método para facilitar pruebas unitarias). */
  protected navigateTo(url: string): void {
    window.location.assign(url);
  }

  hasActiveSessionMarker(): boolean {
    if (!isPlatformBrowser(this.platformId) || typeof sessionStorage === 'undefined') {
      return false;
    }
    return sessionStorage.getItem(ACTIVE_SESSION_MARKER_KEY) === '1';
  }

  clearSessionMarker(): void {
    if (!isPlatformBrowser(this.platformId) || typeof sessionStorage === 'undefined') {
      return;
    }
    sessionStorage.removeItem(ACTIVE_SESSION_MARKER_KEY);
    sessionStorage.removeItem(PENDING_STORAGE_KEY);
  }

  async loadConfig(): Promise<KroniamRuntimeConfig> {
    if (!this.configPromise) {
      this.configPromise = this.fetchConfig();
    }
    return this.configPromise;
  }

  private async fetchConfig(): Promise<KroniamRuntimeConfig> {
    const fallback: KroniamRuntimeConfig = {
      issuer: environment.kroniam.issuer,
      clientId: environment.kroniam.clientId,
      resource: environment.kroniam.resource,
      redirectUri: environment.kroniam.redirectUri,
      postLogoutRedirectUri: environment.kroniam.postLogoutRedirectUri,
    };

    if (!isPlatformBrowser(this.platformId)) {
      return fallback;
    }

    try {
      const resp = await fetch('/kroniam-config.json', { cache: 'no-store' });
      if (!resp.ok) {
        return fallback;
      }
      const data = (await resp.json()) as Partial<KroniamRuntimeConfig>;
      return {
        issuer: (data.issuer || fallback.issuer).replace(/\/+$/, ''),
        clientId: data.clientId ?? fallback.clientId,
        resource: (data.resource || fallback.resource).replace(/\/+$/, ''),
        redirectUri: data.redirectUri || fallback.redirectUri,
        postLogoutRedirectUri: data.postLogoutRedirectUri || fallback.postLogoutRedirectUri,
      };
    } catch {
      return fallback;
    }
  }

  async loadMetadata(issuer?: string): Promise<OidcMetadata> {
    const cfg = await this.loadConfig();
    const resolvedIssuer = (issuer || cfg.issuer).replace(/\/+$/, '');
    if (this.metadataCache && this.metadataCache.issuer === resolvedIssuer) {
      return this.metadataCache.data;
    }
    const resp = await fetch(`${resolvedIssuer}/.well-known/openid-configuration`);
    if (!resp.ok) {
      throw new Error('No se pudo cargar la configuración OpenID Connect de KronIAM.');
    }
    const data = (await resp.json()) as OidcMetadata;
    this.metadataCache = { issuer: resolvedIssuer, data };
    return data;
  }

  async supportsPromptCreate(): Promise<boolean> {
    try {
      const meta = await this.loadMetadata();
      return Array.isArray(meta.prompt_values_supported) && meta.prompt_values_supported.includes('create');
    } catch {
      return false;
    }
  }

  /**
   * Inicia el flujo de código de autorización con PKCE S256 (WebCrypto).
   * - `prompt: 'create'` envía a crear cuenta si KronIAM lo declara en `prompt_values_supported`.
   * - `prompt: 'none'` restaura la sesión silenciosamente tras recargar (F5).
   */
  async startLogin(options?: { prompt?: 'create' | 'none'; returnUrl?: string }): Promise<void> {
    if (!isPlatformBrowser(this.platformId)) return;

    const cfg = await this.loadConfig();
    if (!cfg.clientId) {
      throw new Error('Falta configurar KRONIAM_FRONTEND_CLIENT_ID en kroniam-config.json.');
    }
    const meta = await this.loadMetadata(cfg.issuer);

    const verifier = randomBase64url(32);
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
    const challenge = base64url(digest);
    const state = randomBase64url(32);
    const nonce = randomBase64url(32);

    const safeReturnUrl =
      options?.returnUrl && options.returnUrl.startsWith('/') && !options.returnUrl.startsWith('//')
        ? options.returnUrl
        : '/dashboard';

    const pending: PendingOidcFlow = {
      verifier,
      state,
      nonce,
      returnUrl: safeReturnUrl,
      silent: options?.prompt === 'none',
    };
    sessionStorage.setItem(PENDING_STORAGE_KEY, JSON.stringify(pending));

    const query = new URLSearchParams({
      client_id: cfg.clientId,
      response_type: 'code',
      redirect_uri: cfg.redirectUri,
      scope: 'openid profile email roles',
      state,
      nonce,
      code_challenge: challenge,
      code_challenge_method: 'S256',
      resource: cfg.resource,
    });

    if (options?.prompt === 'none') {
      query.set('prompt', 'none');
    } else if (options?.prompt === 'create' && meta.prompt_values_supported?.includes('create')) {
      query.set('prompt', 'create');
    }

    this.navigateTo(`${meta.authorization_endpoint}?${query.toString()}`);
  }

  /**
   * Procesa el retorno en `/auth/callback`, validando state, iss (RFC 9207) y claims del ID Token.
   */
  async handleCallback(params: URLSearchParams): Promise<{ user: User; returnUrl: string }> {
    const rawPending = sessionStorage.getItem(PENDING_STORAGE_KEY);
    sessionStorage.removeItem(PENDING_STORAGE_KEY);
    if (!rawPending) {
      throw new Error('No hay una solicitud de inicio de sesión activa.');
    }

    const pending = JSON.parse(rawPending) as PendingOidcFlow;
    if (!params.get('state') || params.get('state') !== pending.state) {
      throw new Error('El parámetro state no coincide.');
    }

    const cfg = await this.loadConfig();
    const meta = await this.loadMetadata(cfg.issuer);

    // RFC 9207: verificar siempre iss, incluso ante respuestas con error.
    if (params.get('iss') !== meta.issuer) {
      throw new Error('El emisor (iss) de la respuesta no coincide con KronIAM.');
    }

    const oauthError = params.get('error');
    if (oauthError) {
      if (oauthError === 'login_required' || oauthError === 'consent_required') {
        this.clearSessionMarker();
        throw new OidcInteractionRequiredError(oauthError);
      }
      throw new Error(params.get('error_description') || oauthError);
    }

    const code = params.get('code');
    if (!code) {
      throw new Error('La respuesta de autorización no incluye código.');
    }

    const tokenResp = await fetch(meta.token_endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        grant_type: 'authorization_code',
        client_id: cfg.clientId,
        code,
        redirect_uri: cfg.redirectUri,
        code_verifier: pending.verifier,
      }),
    });

    const tokens = (await tokenResp.json()) as {
      access_token?: string;
      id_token?: string;
      refresh_token?: string;
      expires_in?: number;
      error?: string;
      error_description?: string;
    };

    if (!tokenResp.ok || !tokens.access_token || !tokens.id_token) {
      throw new Error(tokens.error_description || tokens.error || 'No se pudo canjear el código.');
    }

    // Validamos claims críticos del ID Token; la autorización real se comprueba en el backend por introspección.
    const claims = decodeJwtPayload<IdTokenClaims>(tokens.id_token);
    if (claims.iss && claims.iss.replace(/\/+$/, '') !== meta.issuer.replace(/\/+$/, '')) {
      throw new Error('El emisor del ID Token no coincide con KronIAM.');
    }
    if (!audienceIncludes(claims.aud, cfg.clientId)) {
      throw new Error('La audiencia del ID Token no coincide con este cliente.');
    }
    if (typeof claims.exp === 'number' && claims.exp <= Math.floor(Date.now() / 1000)) {
      throw new Error('El ID Token recibido está expirado.');
    }
    if (claims.nonce !== pending.nonce) {
      throw new Error('El nonce del ID Token no coincide.');
    }
    if (!claims.sub) {
      throw new Error('El ID Token no incluye identificador sub.');
    }

    const user: User = {
      id: claims.sub,
      username: claims.name || claims.email || claims.sub,
      email: claims.email || '',
      is_active: true,
      groups: Array.isArray(claims.roles) ? claims.roles : [],
      organization: claims.organization ?? null,
    };

    // Guardamos los tokens exclusivamente en memoria (nunca en localStorage).
    this.store.set({
      accessToken: tokens.access_token,
      idToken: tokens.id_token,
      refreshToken: tokens.refresh_token ?? null,
      accessExp: tokens.expires_in ? Math.floor(Date.now() / 1000) + tokens.expires_in : null,
      userRef: claims.sub,
      organization: claims.organization ?? null,
    });
    this.userStore.setUser(user);
    sessionStorage.setItem(ACTIVE_SESSION_MARKER_KEY, '1');

    return { user, returnUrl: pending.returnUrl || '/dashboard' };
  }

  /**
   * Renueva el token de acceso usando el refresh token en memoria.
   * Guarda el nuevo refresh token antes de exponer el nuevo access token (rotación estricta).
   */
  async refreshTokens(): Promise<{ access: string; access_token: string }> {
    const refreshToken = this.store.refreshToken();
    if (!refreshToken) {
      throw new Error('No hay refresh token en memoria.');
    }

    const cfg = await this.loadConfig();
    const meta = await this.loadMetadata(cfg.issuer);

    const resp = await fetch(meta.token_endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        grant_type: 'refresh_token',
        client_id: cfg.clientId,
        refresh_token: refreshToken,
        resource: cfg.resource,
      }),
    });

    const tokens = (await resp.json()) as {
      access_token?: string;
      id_token?: string;
      refresh_token?: string;
      expires_in?: number;
      error?: string;
    };

    if (!resp.ok || !tokens.access_token) {
      this.clearSessionMarker();
      throw new Error(tokens.error || 'Sesión expirada.');
    }

    const nextIdToken = tokens.id_token ?? this.store.idToken();
    // Contrato de KronIAM: persistir el nuevo refresh token rotado antes de usar el access token.
    this.store.set({
      accessToken: tokens.access_token,
      idToken: nextIdToken,
      refreshToken: tokens.refresh_token ?? refreshToken,
      accessExp: tokens.expires_in ? Math.floor(Date.now() / 1000) + tokens.expires_in : null,
      userRef: this.store.getUserRef(),
      organization: this.store.organization(),
    });

    return { access: tokens.access_token, access_token: tokens.access_token };
  }

  async buildLogoutUrl(): Promise<string | null> {
    if (!isPlatformBrowser(this.platformId)) return null;
    try {
      const cfg = await this.loadConfig();
      const meta = await this.loadMetadata(cfg.issuer);
      if (!meta.end_session_endpoint) return null;

      const query = new URLSearchParams({
        post_logout_redirect_uri: cfg.postLogoutRedirectUri,
      });
      const idToken = this.store.idToken();
      if (idToken) {
        query.set('id_token_hint', idToken);
      } else if (cfg.clientId) {
        query.set('client_id', cfg.clientId);
      }
      return `${meta.end_session_endpoint}?${query.toString()}`;
    } catch {
      return null;
    }
  }
}
