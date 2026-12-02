import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { LeadershipQuestion } from './models';

@Injectable({ providedIn: 'root' })
export class DiscusionApi {
  private http = inject(HttpClient);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  // 👉 Puerto 8006 (tu servicio de liderazgo)
  private readonly BASE = `${this.services.evaluation}/forum`;

  private headers(): HttpHeaders {
    const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
    let headers = new HttpHeaders({
      Accept: 'application/json',
    });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  /** 🔹 Obtener la pregunta del día */
  async getCurrentQuestion(): Promise<LeadershipQuestion> {
    return await firstValueFrom(
      this.http.get<LeadershipQuestion>(`${this.BASE}/current`, {
        headers: this.headers(),
      })
    );
  }

  /** 🔹 Enviar respuesta */
  async postAnswer(content: string): Promise<void> {
    await firstValueFrom(
      this.http.post(
        `${this.BASE}/current/answer`,
        { content },
        {
          headers: this.headers().set('Content-Type', 'application/json'),
        }
      )
    );
  }
}
