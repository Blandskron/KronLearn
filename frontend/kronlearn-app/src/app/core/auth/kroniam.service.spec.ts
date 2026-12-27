import { TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { UserStore } from '../state/user.store';
import { KroniamService, OidcInteractionRequiredError } from './kroniam.service';
import { tokenStore } from './token.store';

function encodeJwt(payload: Record<string, unknown>): string {
  const b64 = (obj: object) =>
    btoa(JSON.stringify(obj)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  return `${b64({ alg: 'RS256', typ: 'JWT' })}.${b64(payload)}.sig`;
}

describe('KroniamService (OIDC Authorization Code + PKCE S256)', () => {
  const issuer = 'http://localhost:8080';
  const clientId = 'kronlearn-fe-client';
  const resource = 'http://localhost:4200';
  const redirectUri = 'http://localhost:4200/auth/callback';

  let service: KroniamService;
  let userStore: UserStore;
  let navigateSpy: ReturnType<typeof vi.spyOn>;

  beforeEach(() => {
    tokenStore().clear();
    sessionStorage.clear();
    localStorage.clear();
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({ providers: [KroniamService, UserStore] });
    service = TestBed.inject(KroniamService);
    userStore = TestBed.inject(UserStore);
    navigateSpy = vi
      .spyOn(service as unknown as { navigateTo: (url: string) => void }, 'navigateTo')
      .mockImplementation(() => undefined);

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url === '/kroniam-config.json') {
          return new Response(
            JSON.stringify({
              issuer,
              clientId,
              resource,
              redirectUri,
              postLogoutRedirectUri: 'http://localhost:4200/login',
            }),
            { status: 200 }
          );
        }
        if (url === `${issuer}/.well-known/openid-configuration`) {
          return new Response(
            JSON.stringify({
              issuer,
              authorization_endpoint: `${issuer}/oauth/authorize`,
              token_endpoint: `${issuer}/oauth/token`,
              end_session_endpoint: `${issuer}/oauth/logout`,
              prompt_values_supported: ['none', 'create'],
            }),
            { status: 200 }
          );
        }
        return new Response(JSON.stringify({ error: 'unexpected_url' }), { status: 404 });
      })
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('startLogin genera PKCE S256, state, nonce, resource y prompt=create cuando se solicita', async () => {
    await service.startLogin({ prompt: 'create', returnUrl: '/cursos/list' });

    expect(navigateSpy).toHaveBeenCalledTimes(1);
    const dest = new URL(navigateSpy.mock.calls[0][0] as string);
    expect(dest.origin + dest.pathname).toBe(`${issuer}/oauth/authorize`);
    expect(dest.searchParams.get('client_id')).toBe(clientId);
    expect(dest.searchParams.get('response_type')).toBe('code');
    expect(dest.searchParams.get('code_challenge_method')).toBe('S256');
    expect(dest.searchParams.get('code_challenge')).toBeTruthy();
    expect(dest.searchParams.get('state')).toBeTruthy();
    expect(dest.searchParams.get('nonce')).toBeTruthy();
    expect(dest.searchParams.get('scope')).toBe('openid profile email roles');
    expect(dest.searchParams.get('resource')).toBe(resource);
    expect(dest.searchParams.get('prompt')).toBe('create');
  });

  it('handleCallback valida state, iss (RFC 9207) y nonce, canjea el código y guarda tokens solo en memoria', async () => {
    await service.startLogin({ returnUrl: '/gamification/points' });
    const dest = new URL(navigateSpy.mock.calls[0][0] as string);
    const state = dest.searchParams.get('state')!;
    const nonce = dest.searchParams.get('nonce')!;

    const idToken = encodeJwt({
      iss: issuer,
      aud: clientId,
      sub: '550e8400-e29b-41d4-a716-446655440000',
      name: 'Ada Lovelace',
      email: 'ada@example.org',
      organization: 'org-kronlearn',
      roles: ['instructor'],
      nonce,
      exp: Math.floor(Date.now() / 1000) + 300,
    });

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url === `${issuer}/oauth/token`) {
          const body = init?.body as URLSearchParams;
          expect(body.get('grant_type')).toBe('authorization_code');
          expect(body.get('code')).toBe('auth-code-123');
          expect(body.get('code_verifier')).toBeTruthy();
          return new Response(
            JSON.stringify({
              access_token: 'opaque-access-1',
              id_token: idToken,
              refresh_token: 'opaque-refresh-1',
              expires_in: 600,
            }),
            { status: 200 }
          );
        }
        return new Response('{}', { status: 404 });
      })
    );

    const res = await service.handleCallback(
      new URLSearchParams({ code: 'auth-code-123', state, iss: issuer })
    );

    expect(res.returnUrl).toBe('/gamification/points');
    expect(res.user.id).toBe('550e8400-e29b-41d4-a716-446655440000');
    expect(res.user.organization).toBe('org-kronlearn');
    expect(userStore.isAuthor()).toBe(true);
    expect(tokenStore().accessToken()).toBe('opaque-access-1');
    expect(tokenStore().refreshToken()).toBe('opaque-refresh-1');
    expect(service.hasActiveSessionMarker()).toBe(true);
    expect(localStorage.length).toBe(0);
  });

  it('handleCallback rechaza respuestas con iss distinto (RFC 9207) o nonce alterado', async () => {
    await service.startLogin();
    const state = new URL(navigateSpy.mock.calls[0][0] as string).searchParams.get('state')!;

    await expect(
      service.handleCallback(new URLSearchParams({ code: 'c', state, iss: 'http://evil.local' }))
    ).rejects.toThrow(/emisor/i);

    await service.startLogin();
    const state2 = new URL(navigateSpy.mock.calls[1][0] as string).searchParams.get('state')!;
    const wrongNonceToken = encodeJwt({
      iss: issuer,
      aud: clientId,
      sub: 'u1',
      nonce: 'tampered-nonce',
      exp: Math.floor(Date.now() / 1000) + 300,
    });
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        new Response(
          JSON.stringify({ access_token: 'a', id_token: wrongNonceToken }),
          { status: 200 }
        )
      )
    );
    await expect(
      service.handleCallback(new URLSearchParams({ code: 'c', state: state2, iss: issuer }))
    ).rejects.toThrow(/nonce/i);
  });

  it('handleCallback convierte login_required en OidcInteractionRequiredError y limpia el marcador', async () => {
    sessionStorage.setItem('kronlearn.oidc.session_active', '1');
    await service.startLogin({ prompt: 'none' });
    const state = new URL(navigateSpy.mock.calls[0][0] as string).searchParams.get('state')!;

    await expect(
      service.handleCallback(new URLSearchParams({ error: 'login_required', state, iss: issuer }))
    ).rejects.toBeInstanceOf(OidcInteractionRequiredError);
    expect(service.hasActiveSessionMarker()).toBe(false);
  });

  it('refreshTokens rota el refresh token en memoria antes de devolver el nuevo access token', async () => {
    tokenStore().set({
      accessToken: 'old-access',
      refreshToken: 'old-refresh',
      idToken: 'old-id',
      userRef: 'u1',
      organization: 'org-1',
    });

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url === '/kroniam-config.json') {
          return new Response(JSON.stringify({ issuer, clientId, resource, redirectUri }), { status: 200 });
        }
        if (url === `${issuer}/.well-known/openid-configuration`) {
          return new Response(
            JSON.stringify({ issuer, authorization_endpoint: `${issuer}/oauth/authorize`, token_endpoint: `${issuer}/oauth/token` }),
            { status: 200 }
          );
        }
        return new Response(
          JSON.stringify({ access_token: 'rotated-access', refresh_token: 'rotated-refresh', expires_in: 600 }),
          { status: 200 }
        );
      })
    );

    const out = await service.refreshTokens();
    expect(out.access).toBe('rotated-access');
    expect(tokenStore().accessToken()).toBe('rotated-access');
    expect(tokenStore().refreshToken()).toBe('rotated-refresh');
  });
});
