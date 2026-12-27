import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, Router, RouterStateSnapshot, UrlTree, provideRouter } from '@angular/router';
import { afterEach, describe, expect, it } from 'vitest';
import { UserStore } from '../state/user.store';
import { AuthorGuard } from './author.guard';

describe('AuthorGuard (auditoría learning-paths, Ciclo 5)', () => {
  afterEach(() => TestBed.resetTestingModule());

  const run = (groups: string[]) => {
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    TestBed.inject(UserStore).setUser({ id: 1, username: 'u', email: 'u@example.com', groups } as never);
    return TestBed.runInInjectionContext(() => AuthorGuard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot));
  };

  it('deja pasar a instructores y administradores', () => {
    expect(run(['instructor'])).toBe(true);
    expect(run(['admin'])).toBe(true);
  });

  it('manda a /forbidden al resto', () => {
    const result = run(['student']);
    expect(result instanceof UrlTree).toBe(true);
    expect(TestBed.inject(Router).serializeUrl(result as UrlTree)).toBe('/forbidden');
  });
});
