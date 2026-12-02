import { TestBed } from '@angular/core/testing';
import { PLATFORM_ID } from '@angular/core';
import { SafeStorageService } from './safe-storage.service';

describe('SafeStorageService', () => {
  it('returns null safely on server platform without throwing', () => {
    TestBed.configureTestingModule({
      providers: [{ provide: PLATFORM_ID, useValue: 'server' }],
    });
    const svc = TestBed.inject(SafeStorageService);
    expect(svc.getLocal('any-key')).toBeNull();
    expect(() => svc.setLocal('any-key', 'val')).not.toThrow();
    expect(() => svc.removeLocal('any-key')).not.toThrow();
    expect(svc.getJson('any-key')).toBeNull();
  });

  it('reads, writes, and parses JSON safely in browser platform', () => {
    TestBed.configureTestingModule({
      providers: [{ provide: PLATFORM_ID, useValue: 'browser' }],
    });
    const svc = TestBed.inject(SafeStorageService);
    svc.setJson('kl.test.key', { ok: true, count: 3 });
    expect(svc.getJson<{ ok: boolean; count: number }>('kl.test.key')).toEqual({ ok: true, count: 3 });
    svc.removeLocal('kl.test.key');
    expect(svc.getLocal('kl.test.key')).toBeNull();
  });
});
