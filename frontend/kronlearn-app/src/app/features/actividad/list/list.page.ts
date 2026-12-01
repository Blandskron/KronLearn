import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { ActividadApi, Training } from '../actividad.api';

@Component({
  standalone: true,
  selector: 'actividad-list-page',
  templateUrl: './list.page.html',
  styleUrls: ['./list.page.css'],
  imports: [CommonModule],
})
export class ActividadListPage implements OnInit {
  private api = inject(ActividadApi);
  private router = inject(Router);

  trainings = signal<Training[]>([]);
  loading = signal<boolean>(true);

  async ngOnInit() {
    try {
      const data = await this.api.getAll();
      this.trainings.set(data);
    } catch (err) {
      console.error('❌ Error al cargar actividades', err);
    } finally {
      this.loading.set(false);
    }
  }

  start() {
    this.router.navigate(['/actividad/play']);
  }
}
