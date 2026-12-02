import { ErrorHandler, Injectable, inject } from '@angular/core';
import { ToastService } from '../../shared/services/toast.service';

@Injectable()
export class GlobalErrorHandler implements ErrorHandler {
  private readonly toast = inject(ToastService);

  handleError(error: unknown): void {
    console.error('[KronLearn ErrorHandler]', error);
    if (typeof window !== 'undefined') {
      this.toast.error('Ocurrió un error inesperado. Si persiste, recarga la página.');
    }
  }
}
