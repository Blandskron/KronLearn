import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, Router, RouterStateSnapshot, UrlTree } from '@angular/router';
import { firstValueFrom, isObservable, throwError } from 'rxjs';
import { vi } from 'vitest';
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
    tokenStore().set({ accessToken: 'valid-jwt', refreshToken: 'ref' });
    const result = TestBed.runInInjectionContext(() =>
      AuthGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot)
    );
    expect(result).toBe(true);
  });
});
