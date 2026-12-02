export class StorageUtil {
  private static isBrowser(): boolean {
    return typeof window !== 'undefined' && typeof window.sessionStorage !== 'undefined';
  }

  static setSession(key: string, value: unknown): void {
    if (this.isBrowser()) sessionStorage.setItem(key, JSON.stringify(value));
  }

  static getSession<T>(key: string): T | null {
    if (!this.isBrowser()) return null;
    const item = sessionStorage.getItem(key);
    return item ? (JSON.parse(item) as T) : null;
  }

  static removeSession(key: string): void {
    if (this.isBrowser()) sessionStorage.removeItem(key);
  }

  static clearSession(): void {
    if (this.isBrowser()) sessionStorage.clear();
  }

  static setLocal(key: string, value: unknown): void {
    if (this.isBrowser()) localStorage.setItem(key, JSON.stringify(value));
  }

  static getLocal<T>(key: string): T | null {
    if (!this.isBrowser()) return null;
    const item = localStorage.getItem(key);
    return item ? (JSON.parse(item) as T) : null;
  }

  static removeLocal(key: string): void {
    if (this.isBrowser()) localStorage.removeItem(key);
  }

  static clearLocal(): void {
    if (!this.isBrowser()) return;
    const savedTheme = localStorage.getItem('kronlearn.theme');
    localStorage.clear();
    if (savedTheme !== null) {
      localStorage.setItem('kronlearn.theme', savedTheme);
    }
  }
}
