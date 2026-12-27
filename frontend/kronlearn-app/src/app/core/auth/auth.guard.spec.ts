import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, Router, RouterStateSnapshot, UrlTree } from '@angular/router';
import { firstValueFrom, isObservable, of, throwError } from 'rxjs';
import { vi } from 'vitest';
import { UserStore } from '../state/user.store';
import { AuthGuard } from './auth.guard';
import { AuthService } from './auth.service';
import { tokenStore } from './token.store';

describe('AuthGuard', () => {
  it('redirecciona a /login cuando no hay token ni sesión recuperable', async () => {
    localStorage.clear();
    const fakeTree = {} as UrlTree;
    const routerSpy = { parseUrl: vi.fn().mockReturnValue(fakeTree) };
    const authSpy = { refresh: vi.fn().mockReturnValue(throwError(() => new Error('no-session'))) };

    TestBed.configureTestingModule({
      providers: [
        { provide: Router, useValue: routerSpy },
        { provide: AuthService, useValue: authSpy },
      ],
    });

    tokenStore().clear();
    const raw = TestBed.runInInjectionContext(() =>
      AuthGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot)
    );
    const result = isObservable(raw) ? await firstValueFrom(raw) : raw;
    expect(routerSpy.parseUrl).toHaveBeenCalledWith('/login');
    expect(result).toBe(fakeTree);
  });

  it('permite acceso cuando hay token válido', () => {
    TestBed.configureTestingModule({
      providers: [
        { provide: Router, useValue: { parseUrl: vi.fn() } },
        { provide: AuthService, useValue: { refresh: vi.fn() } },
      ],
    });
    tokenStore().set({ accessToken: 'valid-jwt' });
    const result = TestBed.runInInjectionContext(() =>
      AuthGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot)
    );
    expect(result).toBe(true);
  });

  it('tras F5 restaura sesión vía refresh() e hidrata UserStore con me()', async () => {
    const authSpy = {
      refresh: vi.fn().mockReturnValue(of({ access: 'new-acc' })),
      me: vi.fn().mockReturnValue(
        of({ id: 1, username: 'admin', email: 'admin@kronlearn.ai', is_active: true, groups: ['admin'] })
      ),
    };

    TestBed.configureTestingModule({
      providers: [
        UserStore,
        { provide: Router, useValue: { parseUrl: vi.fn() } },
        { provide: AuthService, useValue: authSpy },
      ],
    });

    tokenStore().clear();
    const raw = TestBed.runInInjectionContext(() =>
      AuthGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot)
    );
    const result = isObservable(raw) ? await firstValueFrom(raw) : raw;
    expect(result).toBe(true);
    expect(authSpy.refresh).toHaveBeenCalledTimes(1);
    expect(authSpy.me).toHaveBeenCalledTimes(1);
  });

  it('tras F5 con sesión activa en KronIAM intenta restauración silenciosa (prompt=none)', async () => {
    const authSpy = {
      refresh: vi.fn().mockReturnValue(throwError(() => new Error('no-memory-refresh'))),
      hasActiveSession: vi.fn().mockReturnValue(true),
      trySilentRestore: vi.fn().mockResolvedValue(undefined),
    };
    const routerSpy = { parseUrl: vi.fn(), navigateByUrl: vi.fn() };

    TestBed.configureTestingModule({
      providers: [
        UserStore,
        { provide: Router, useValue: routerSpy },
        { provide: AuthService, useValue: authSpy },
      ],
    });

    tokenStore().clear();
    const raw = TestBed.runInInjectionContext(() =>
      AuthGuard({} as ActivatedRouteSnapshot, { url: '/cursos/list' } as RouterStateSnapshot)
    );
    const result = isObservable(raw) ? await firstValueFrom(raw) : raw;
    expect(result).toBe(false);
    expect(authSpy.trySilentRestore).toHaveBeenCalledWith('/cursos/list');
    expect(routerSpy.parseUrl).not.toHaveBeenCalled();
  });
});
