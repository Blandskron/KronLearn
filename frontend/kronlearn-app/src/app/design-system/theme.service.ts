import { DestroyRef, Injectable, PLATFORM_ID, computed, effect, inject, signal } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { SafeStorageService } from '../core/platform/safe-storage.service';

export type ThemeMode = 'dark' | 'light' | 'system';

const THEME_STORAGE_KEY = 'kronlearn.theme';

@Injectable({ providedIn: 'root' })
export class ThemeService {
  private readonly isBrowser = isPlatformBrowser(inject(PLATFORM_ID));
  private readonly storage = inject(SafeStorageService);
  private readonly destroyRef = inject(DestroyRef);

  private readonly systemPrefersLight = signal<boolean>(this.readSystemLight());
  readonly mode = signal<ThemeMode>(this.loadInitialMode());

  readonly resolvedTheme = computed<'dark' | 'light'>(() => {
    const current = this.mode();
    if (current !== 'system') return current;
    return this.systemPrefersLight() ? 'light' : 'dark';
  });

  constructor() {
    if (this.isBrowser && typeof window.matchMedia === 'function') {
      const mql = window.matchMedia('(prefers-color-scheme: light)');
      const onChange = (event: MediaQueryListEvent) => this.systemPrefersLight.set(event.matches);
      mql.addEventListener?.('change', onChange);
      this.destroyRef.onDestroy(() => mql.removeEventListener?.('change', onChange));
    }

    effect(() => {
      const resolved = this.resolvedTheme();
      const mode = this.mode();
      if (this.isBrowser) {
        document.documentElement.setAttribute('data-theme', resolved);
        this.storage.setLocal(THEME_STORAGE_KEY, mode);
      }
    });
  }

  setMode(mode: ThemeMode): void {
    this.mode.set(mode);
  }

  toggleTheme(): void {
    this.mode.set(this.resolvedTheme() === 'dark' ? 'light' : 'dark');
  }

  cycleMode(): void {
    this.toggleTheme();
  }

  private readSystemLight(): boolean {
    if (!this.isBrowser || typeof window.matchMedia !== 'function') return false;
    return window.matchMedia('(prefers-color-scheme: light)').matches;
  }

  private loadInitialMode(): ThemeMode {
    const saved = this.storage.getLocal(THEME_STORAGE_KEY);
    if (saved === 'dark' || saved === 'light' || saved === 'system') {
      return saved;
    }
    // Marca luminosa por defecto (como las apps de idiomas que inspiran a KronLearn).
    return 'light';
  }
}
