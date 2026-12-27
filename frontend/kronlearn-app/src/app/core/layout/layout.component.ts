import { ChangeDetectionStrategy, Component, computed, OnInit, OnDestroy, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterOutlet } from '@angular/router';
import { TopbarComponent } from './topbar/topbar.component';
import { tokenStore } from '../auth/token.store';
import { FatigueMonitorService } from '../../shared/services/fatigue-monitor.service';
import { FatigueModalComponent } from '../../shared/components/fatigue-modal/fatigue-modal.component';

@Component({
  selector: 'app-layout',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    CommonModule,
    RouterOutlet,
    TopbarComponent,
    FatigueModalComponent
  ],
  templateUrl: './layout.component.html',
  styleUrls: ['./layout.component.css'],
})
export class LayoutComponent implements OnInit, OnDestroy {
  private fatigueMonitor = inject(FatigueMonitorService);

  /** Verifica si existe token JWT activo */
  isAuthed = computed(() => !!tokenStore().accessToken());

  ngOnInit() {
    if (this.isAuthed()) {
      // 🔹 Inicia el monitoreo de fatiga al ingresar al dashboard
      this.fatigueMonitor.start();
    }
  }

  ngOnDestroy() {
    // 🔹 Detiene el monitoreo si el layout se desmonta
    this.fatigueMonitor.stop();
  }
}
