import { TestBed } from '@angular/core/testing';
import { PLATFORM_ID } from '@angular/core';
import { ThemeService } from './theme.service';

describe('ThemeService', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute('data-theme');
  });

  it('defaults to dark mode and toggles cleanly between dark and light', () => {
    TestBed.configureTestingModule({
      providers: [{ provide: PLATFORM_ID, useValue: 'browser' }],
    });
    const service = TestBed.inject(ThemeService);
    expect(service.resolvedTheme()).toBe('dark');

    service.toggleTheme();
    TestBed.flushEffects();
    expect(service.resolvedTheme()).toBe('light');
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');
    expect(localStorage.getItem('kronlearn.theme')).toBe('light');

    service.cycleMode();
    TestBed.flushEffects();
    expect(service.resolvedTheme()).toBe('dark');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('operates safely on server platform without touching DOM', () => {
    TestBed.configureTestingModule({
      providers: [{ provide: PLATFORM_ID, useValue: 'server' }],
    });
    const service = TestBed.inject(ThemeService);
    expect(service.resolvedTheme()).toBe('dark');
    expect(() => service.setMode('light')).not.toThrow();
    expect(service.resolvedTheme()).toBe('light');
  });
});
