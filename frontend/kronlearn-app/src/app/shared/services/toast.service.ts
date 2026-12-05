import { Injectable, signal } from '@angular/core';

export type ToastType = 'success' | 'error' | 'info' | 'warning';

@Injectable({ providedIn: 'root' })
export class ToastService {
  message = signal<string | null>(null);
  type = signal<ToastType>('info');
  private hideTimer: ReturnType<typeof setTimeout> | null = null;

  show(msg: string, type: ToastType = 'info') {
    // Un aviso nuevo reinicia el temporizador: el anterior ya no puede ocultarlo antes de tiempo.
    if (this.hideTimer !== null) {
      clearTimeout(this.hideTimer);
    }
    this.message.set(msg);
    this.type.set(type);
    this.hideTimer = setTimeout(() => {
      this.message.set(null);
      this.hideTimer = null;
    }, 3500);
  }

  success(msg: string) {
    this.show(msg, 'success');
  }

  error(msg: string) {
    this.show(msg, 'error');
  }

  info(msg: string) {
    this.show(msg, 'info');
  }

  warning(msg: string) {
    this.show(msg, 'warning');
  }
}
