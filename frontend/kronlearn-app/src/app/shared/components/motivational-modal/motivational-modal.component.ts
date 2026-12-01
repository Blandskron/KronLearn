import { Component, Input, OnDestroy, OnInit, SimpleChanges, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { NotificationsApi } from '../../../features/notifications/notifications.api';

@Component({
  selector: 'app-motivational-modal',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './motivational-modal.component.html',
  styleUrls: ['./motivational-modal.component.css'],
  providers: [NotificationsApi] // 👈 agregado aquí
})
export class MotivationalModalComponent implements OnInit, OnDestroy {
  @Input() visible = false;
  private api = inject(NotificationsApi);

  animal: any = null;
  private intervalId?: any;

  ngOnInit() {
    if (this.visible) this.startRotation();
  }

  ngOnChanges(changes: SimpleChanges) {
    if (changes['visible']) {
      if (this.visible) this.startRotation();
      else this.stopRotation();
    }
  }

  ngOnDestroy() {
    this.stopRotation();
  }

  startRotation() {
    this.stopRotation();
    this.fetchAnimal();
    this.intervalId = setInterval(() => this.fetchAnimal(), 4000);
  }

  stopRotation() {
    if (this.intervalId) {
      clearInterval(this.intervalId);
      this.intervalId = undefined;
    }
  }

  fetchAnimal() {
    this.api.getMotivationalAnimal().subscribe({
      next: (data) => (this.animal = data),
      error: () => {
        this.stopRotation();
        this.animal = {
          name: 'Explorador Interno',
          description: 'A veces no necesitamos respuestas externas, solo un respiro profundo.',
          strengths: ['Paciencia', 'Autoconfianza', 'Resiliencia'],
        };
      },
    });
  }
}
