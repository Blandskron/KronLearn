import { TestBed } from '@angular/core/testing';
import { UserStore } from './user.store';

describe('UserStore', () => {
  beforeEach(() => localStorage.clear());

  it('persiste usuario y roles tras recarga', () => {
    TestBed.configureTestingModule({});
    const store = TestBed.inject(UserStore);
    store.setUser({ id: 1, username: 'ada', email: 'ada@kronlearn.ai', groups: ['admin'] } as any);

    expect(store.isLoggedIn()).toBeTrue();
    expect(store.isAdmin()).toBeTrue();
    expect(localStorage.getItem('kronlearn.user')).toContain('ada');

    store.clear();
    expect(store.isLoggedIn()).toBeFalse();
    expect(localStorage.getItem('kronlearn.user')).toBeNull();
  });
});
