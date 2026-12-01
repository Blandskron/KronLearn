import { TestBed } from '@angular/core/testing';
import { Router, UrlTree } from '@angular/router';
import { AuthGuard } from './auth.guard';
import { tokenStore } from './token.store';

describe('AuthGuard', () => {
  it('redirecciona a /login cuando no hay token', () => {
    localStorage.clear();
    const routerSpy = jasmine.createSpyObj<Router>('Router', ['parseUrl']);
    const fakeTree = {} as UrlTree;
    routerSpy.parseUrl.and.returnValue(fakeTree);

    TestBed.configureTestingModule({
      providers: [{ provide: Router, useValue: routerSpy }],
    });

    tokenStore().clear();
    const result = TestBed.runInInjectionContext(() => AuthGuard({} as any, {} as any));
    expect(routerSpy.parseUrl).toHaveBeenCalledWith('/login');
    expect(result).toBe(fakeTree);
  });

  it('permite acceso cuando hay token válido', () => {
    TestBed.configureTestingModule({
      providers: [{ provide: Router, useValue: jasmine.createSpyObj('Router', ['parseUrl']) }],
    });
    tokenStore().set({ accessToken: 'valid-jwt', refreshToken: 'ref' });
    const result = TestBed.runInInjectionContext(() => AuthGuard({} as any, {} as any));
    expect(result).toBeTrue();
  });
});
