import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, Router, RouterStateSnapshot, UrlTree } from '@angular/router';
import { vi } from 'vitest';
import { ENV_SERVICES } from '../config/environment.token';
import { authInterceptor } from '../http/auth.interceptor';
import { UserStore } from '../state/user.store';
import { AdminGuard } from './admin.guard';
import { GuestGuard } from './guest.guard';
import { tokenStore } from './token.store';

describe('GuestGuard, AdminGuard y authInterceptor (Ciclo 3)', () => {
  beforeEach(() => {
    tokenStore().clear();
    TestBed.resetTestingModule();
  });

  it('GuestGuard redirige a /dashboard cuando ya existe token activo en memoria', () => {
    const fakeTree = {} as UrlTree;
    const routerSpy = { parseUrl: vi.fn().mockReturnValue(fakeTree) };
    TestBed.configureTestingModule({
      providers: [{ provide: Router, useValue: routerSpy }],
    });

    tokenStore().set({ accessToken: 'active-jwt' });
    const res = TestBed.runInInjectionContext(() =>
      GuestGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot)
    );
    expect(routerSpy.parseUrl).toHaveBeenCalledWith('/dashboard');
    expect(res).toBe(fakeTree);
  });

  it('AdminGuard permite admin y curriculum:admin y bloquea usuarios regulares devolviendo UrlTree', () => {
    const forbiddenTree = {} as UrlTree;
    const routerSpy = { parseUrl: vi.fn().mockReturnValue(forbiddenTree) };
    TestBed.configureTestingModule({
      providers: [UserStore, { provide: Router, useValue: routerSpy }],
    });

    const userStore = TestBed.inject(UserStore);
    userStore.setUser({ id: 1, username: 'u', email: 'u@x.com', is_active: true, groups: ['user'] });
    const denied = TestBed.runInInjectionContext(() =>
      AdminGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot)
    );
    expect(denied).toBe(forbiddenTree);

    userStore.setUser({ id: 2, username: 'a', email: 'a@x.com', is_active: true, groups: ['curriculum:admin'] });
    const allowed = TestBed.runInInjectionContext(() =>
      AdminGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot)
    );
    expect(allowed).toBe(true);
  });

  it('authInterceptor solo adjunta Bearer y withCredentials a orígenes confiables de KronLearn', () => {
    TestBed.configureTestingModule({
      providers: [
        {
          provide: ENV_SERVICES,
          useValue: { profile: 'http://localhost:8001', gamification: '/api/gamification' },
        },
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
      ],
    });

    tokenStore().set({ accessToken: 'secret-opaque-token' });
    const http = TestBed.inject(HttpClient);
    const httpMock = TestBed.inject(HttpTestingController);

    http.get('http://localhost:8001/api/v1/profile/me').subscribe();
    const internalReq = httpMock.expectOne('http://localhost:8001/api/v1/profile/me');
    expect(internalReq.request.headers.get('Authorization')).toBe('Bearer secret-opaque-token');
    expect(internalReq.request.withCredentials).toBe(true);
    internalReq.flush({});

    http.get('https://external.example.com/public.json').subscribe();
    const externalReq = httpMock.expectOne('https://external.example.com/public.json');
    expect(externalReq.request.headers.has('Authorization')).toBe(false);
    expect(externalReq.request.withCredentials).toBe(false);
    externalReq.flush({});

    httpMock.verify();
  });
});
