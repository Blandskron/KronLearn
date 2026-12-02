import { Injectable, PLATFORM_ID, computed, effect, inject, signal } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';

export type ThemeMode = 'dark' | 'light' | 'system';

const THEME_STORAGE_KEY = 'kronlearn.theme';

@Injectable({ providedIn: 'root' })
export class ThemeService {
  private readonly platformId = inject(PLATFORM_ID);
  private readonly isBrowser = isPlatformBrowser(this.platformId);

  readonly mode = signal<ThemeMode>(this.loadInitialMode());

  readonly resolvedTheme = computed<'dark' | 'light'>(() => {
    const current = this.mode();
    if (current !== 'system') return current;
    if (this.isBrowser && window.matchMedia('(prefers-color-scheme: light)').matches) {
      return 'light';
    }
    return 'dark';
  });

  constructor() {
    effect(() => {
      const resolved = this.resolvedTheme();
      const mode = this.mode();
      if (this.isBrowser) {
        document.documentElement.setAttribute('data-theme', resolved);
        try {
          localStorage.setItem(THEME_STORAGE_KEY, mode);
        } catch {
          // Ignorar errores de almacenamiento restringido
        }
      }
    });
  }

  setMode(mode: ThemeMode): void {
    this.mode.set(mode);
  }

  cycleMode(): void {
    const order: ThemeMode[] = ['dark', 'light', 'system'];
    const idx = order.indexOf(this.mode());
    this.mode.set(order[(idx + 1) % order.length]);
  }

  private loadInitialMode(): ThemeMode {
    if (!this.isBrowser) return 'dark';
    try {
      const saved = localStorage.getItem(THEME_STORAGE_KEY);
      if (saved === 'dark' || saved === 'light' || saved === 'system') {
        return saved;
      }
    } catch {
      // Ignorar errores de almacenamiento
    }
    return 'dark';
  }
}
