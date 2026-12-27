import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { vi } from 'vitest';
import { ProfileStore } from '../../features/profile/profile.store';
import { UserStore } from '../state/user.store';
import { AuthService } from './auth.service';
import { KroniamService } from './kroniam.service';
import { tokenStore } from './token.store';

describe('AuthService & tokenStore (KronIAM OIDC)', () => {
  beforeEach(() => {
    tokenStore().clear();
    sessionStorage.clear();
    localStorage.clear();
    TestBed.resetTestingModule();
  });

  it('deduplica llamadas concurrentes a refresh() en modo single-flight sobre KronIAM', async () => {
    let resolveRefresh!: (val: { access: string; access_token: string }) => void;
    const refreshPromise = new Promise<{ access: string; access_token: string }>((resolve) => {
      resolveRefresh = resolve;
    });

    const kroniamSpy = {
      refreshTokens: vi.fn().mockReturnValue(refreshPromise),
      buildLogoutUrl: vi.fn(),
      startLogin: vi.fn(),
      supportsPromptCreate: vi.fn(),
      hasActiveSessionMarker: vi.fn().mockReturnValue(false),
      clearSessionMarker: vi.fn(),
    };

    TestBed.configureTestingModule({
      providers: [
        AuthService,
        UserStore,
        { provide: ProfileStore, useValue: { clear: vi.fn() } },
        { provide: KroniamService, useValue: kroniamSpy },
        { provide: Router, useValue: { navigateByUrl: vi.fn() } },
      ],
    });

    const service = TestBed.inject(AuthService);
    const p1 = firstValueFrom(service.refresh());
    const p2 = firstValueFrom(service.refresh());
    const p3 = firstValueFrom(service.refresh());

    expect(kroniamSpy.refreshTokens).toHaveBeenCalledTimes(1);

    resolveRefresh({ access: 'new-opaque-access', access_token: 'new-opaque-access' });
    const [r1, r2, r3] = await Promise.all([p1, p2, p3]);

    expect([r1.access, r2.access, r3.access]).toEqual([
      'new-opaque-access',
      'new-opaque-access',
      'new-opaque-access',
    ]);
  });

  it('logout() limpia la sesión local y redirige a end_session_endpoint de KronIAM', async () => {
    const kroniamSpy = {
      buildLogoutUrl: vi.fn().mockResolvedValue('http://localhost:8080/oauth/logout?id_token_hint=idt'),
      refreshTokens: vi.fn(),
      startLogin: vi.fn(),
      supportsPromptCreate: vi.fn(),
      hasActiveSessionMarker: vi.fn().mockReturnValue(true),
      clearSessionMarker: vi.fn(),
    };
    const routerSpy = { navigateByUrl: vi.fn() };

    TestBed.configureTestingModule({
      providers: [
        AuthService,
        UserStore,
        { provide: ProfileStore, useValue: { clear: vi.fn() } },
        { provide: KroniamService, useValue: kroniamSpy },
        { provide: Router, useValue: routerSpy },
      ],
    });

    tokenStore().set({ accessToken: 'opaque-acc', idToken: 'idt', refreshToken: 'ref' });
    const service = TestBed.inject(AuthService);
    const redirectSpy = vi
      .spyOn(service as unknown as { redirectExternal: (url: string) => void }, 'redirectExternal')
      .mockImplementation(() => undefined);

    await firstValueFrom(service.logout());

    expect(kroniamSpy.buildLogoutUrl).toHaveBeenCalledTimes(1);
    expect(kroniamSpy.clearSessionMarker).toHaveBeenCalledTimes(1);
    expect(tokenStore().accessToken()).toBeNull();
    expect(tokenStore().refreshToken()).toBeNull();
    expect(redirectSpy).toHaveBeenCalledWith('http://localhost:8080/oauth/logout?id_token_hint=idt');
  });

  it('tokenStore.getUserRef() extrae sub de userRef directo o del idToken en Base64URL', () => {
    tokenStore().set({ accessToken: 'opaque-token', userRef: '550e8400-e29b-41d4-a716-446655440000' });
    expect(tokenStore().getUserRef()).toBe('550e8400-e29b-41d4-a716-446655440000');

    const payloadJson = JSON.stringify({ sub: 'user-99_a?>>', roles: ['admin'] });
    const base64Url = btoa(payloadJson).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    tokenStore().set({ accessToken: 'opaque-token', idToken: `hdr.${base64Url}.sig` });
    expect(tokenStore().getUserRef()).toBe('user-99_a?>>');
  });

  it('no guarda tokens en localStorage y purga las claves heredadas al cerrar sesión', () => {
    localStorage.setItem('token', 'legacy-jwt');
    localStorage.setItem('kronlearn.auth', JSON.stringify({ refreshToken: 'legacy-ref' }));
    localStorage.setItem('kronlearn.user', JSON.stringify({ username: 'old' }));

    tokenStore().set({ accessToken: 'opaque-acc', refreshToken: 'opaque-ref', idToken: 'id.tok.sig' });
    expect(Object.values({ ...localStorage }).join('')).not.toContain('opaque-acc');
    expect(Object.values({ ...localStorage }).join('')).not.toContain('opaque-ref');

    tokenStore().clear();
    expect(localStorage.getItem('token')).toBeNull();
    expect(localStorage.getItem('kronlearn.auth')).toBeNull();
    expect(localStorage.getItem('kronlearn.user')).toBeNull();
    expect(tokenStore().accessToken()).toBeNull();
  });
});
