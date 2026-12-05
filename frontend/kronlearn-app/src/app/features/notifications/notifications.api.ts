import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { Notification } from './models';

@Injectable({ providedIn: 'root' })
export class NotificationsApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);

  mine() {
    return this.http.get<{ items: Notification[]; total: number }>(
      `${this.endpoints.notifications}/api/v1/notifications/me`
    );
  }

  markAll() {
    return this.http.post(
      `${this.endpoints.notifications}/api/v1/notifications/mark-all-read`,
      {}
    );
  }

  markOne(id: number) {
    return this.http.patch(
      `${this.endpoints.notifications}/api/v1/notifications/${id}/read`,
      {}
    );
  }

  send(dto: Notification) {
    return this.http.post(
      `${this.endpoints.notifications}/api/v1/notifications/send`,
      dto
    );
  }

  getMotivationalAnimal() {
    return this.http.get<{ name: string; description: string; strengths: any }>(
      `${this.endpoints.notifications}/api/v1/notifications/animal-random`
    );
  }
}
