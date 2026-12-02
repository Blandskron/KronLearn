import { Injectable, PLATFORM_ID, inject } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';

@Injectable({ providedIn: 'root' })
export class SafeStorageService {
  private readonly isBrowser = isPlatformBrowser(inject(PLATFORM_ID));

  getLocal(key: string): string | null {
    if (!this.isBrowser) return null;
    try {
      return window.localStorage.getItem(key);
    } catch {
      return null;
    }
  }

  setLocal(key: string, value: string): void {
    if (!this.isBrowser) return;
    try {
      window.localStorage.setItem(key, value);
    } catch {
      // Ignorar almacenamiento bloqueado por privacidad del navegador
    }
  }

  removeLocal(key: string): void {
    if (!this.isBrowser) return;
    try {
      window.localStorage.removeItem(key);
    } catch {
      // Ignorar errores de almacenamiento
    }
  }

  getJson<T>(key: string): T | null {
    const raw = this.getLocal(key);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as T;
    } catch {
      return null;
    }
  }

  setJson<T>(key: string, value: T): void {
    this.setLocal(key, JSON.stringify(value));
  }
}
