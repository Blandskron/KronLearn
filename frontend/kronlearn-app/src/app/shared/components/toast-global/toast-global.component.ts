import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { ToastService } from '../../services/toast.service';

@Component({
  standalone: true,
  selector: 'app-toast-global',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './toast-global.component.html',
  styleUrls: ['./toast-global.component.css']
})
export class ToastGlobalComponent {
  toast = inject(ToastService);
}
