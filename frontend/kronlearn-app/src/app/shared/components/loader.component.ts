import { ChangeDetectionStrategy, Component } from '@angular/core';

@Component({
  selector: 'app-loader',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `<div class="loader">Cargando...</div>`,
  styles: [`.loader{padding:16px;text-align:center;opacity:0.7}`]
})
export class LoaderComponent {}
