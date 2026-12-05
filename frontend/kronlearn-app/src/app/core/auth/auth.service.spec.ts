import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { Subject, of } from 'rxjs';
import { vi } from 'vitest';
import { AuthApi } from '../../features/auth/auth.api';
import { RefreshResponse } from '../../features/auth/models';
import { UserStore } from '../state/user.store';
import { AuthService } from './auth.service';
import { tokenStore } from './token.store';

describe('AuthService & tokenStore (Ciclo 1)', () => {
  beforeEach(() => {
    tokenStore().clear();
    TestBed.resetTestingModule();
  });

  it('deduplica llamadas concurrentes a refresh() en modo single-flight y guarda tokens incluso sin refresh en memoria', () => {
    const refreshSubject = new Subject<RefreshResponse>();
    const apiSpy = {
      refresh: vi.fn().mockReturnValue(refreshSubject.asObservable()),
      logout: vi.fn(),
      login: vi.fn(),
      register: vi.fn(),
      me: vi.fn(),
    };

    TestBed.configureTestingModule({
      providers: [
        AuthService,
        UserStore,
        { provide: AuthApi, useValue: apiSpy },
        { provide: Router, useValue: { navigateByUrl: vi.fn() } },
      ],
    });

    const service = TestBed.inject(AuthService);
    const results: string[] = [];

    service.refresh().subscribe((r) => results.push(r.access));
    service.refresh().subscribe((r) => results.push(r.access));
    service.refresh().subscribe((r) => results.push(r.access));

    expect(apiSpy.refresh).toHaveBeenCalledTimes(1);

    refreshSubject.next({ access: 'new-access' });
    refreshSubject.complete();

    expect(results).toEqual(['new-access', 'new-access', 'new-access']);
    expect(tokenStore().accessToken()).toBe('new-access');
    expect(apiSpy.refresh).toHaveBeenCalledWith();
  });

  it('logout() revoca la sesión de la cookie sin manejar refresh tokens en JavaScript', () => {
    const apiSpy = {
      logout: vi.fn().mockReturnValue(of({ message: 'Sesión cerrada' })),
      refresh: vi.fn(),
      login: vi.fn(),
      register: vi.fn(),
      me: vi.fn(),
    };
    const routerSpy = { navigateByUrl: vi.fn() };

    TestBed.configureTestingModule({
      providers: [
        AuthService,
        UserStore,
        { provide: AuthApi, useValue: apiSpy },
        { provide: Router, useValue: routerSpy },
      ],
    });

    tokenStore().set({ accessToken: 'acc' });
    const service = TestBed.inject(AuthService);

    service.logout().subscribe();

    expect(apiSpy.logout).toHaveBeenCalledWith();
    expect(tokenStore().accessToken()).toBeNull();
    expect(routerSpy.navigateByUrl).toHaveBeenCalledWith('/login');
  });

  it('tokenStore.getUserRef() decodifica payloads JWT en Base64URL con - y _', () => {
    // Payload '{"sub":"user-99_a?>>"}' en Base64URL contiene '-' y '_'
    const payloadJson = JSON.stringify({ sub: 'user-99_a?>>', groups: ['admin'] });
    const base64Url = btoa(payloadJson).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    tokenStore().set({ accessToken: `hdr.${base64Url}.sig` });

    expect(tokenStore().getUserRef()).toBe('user-99_a?>>');
  });

  it('no guarda tokens en localStorage y purga las claves heredadas al cerrar sesión', () => {
    localStorage.setItem('token', 'legacy-jwt');
    localStorage.setItem('kronlearn.auth', JSON.stringify({ refreshToken: 'legacy-ref' }));

    tokenStore().set({ accessToken: 'acc' });
    expect(Object.values({ ...localStorage }).join('')).not.toContain('acc');

    tokenStore().clear();
    expect(localStorage.getItem('token')).toBeNull();
    expect(localStorage.getItem('kronlearn.auth')).toBeNull();
    expect(tokenStore().accessToken()).toBeNull();
  });
});
