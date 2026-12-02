import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';

// === Tipos ===
export interface Palabra {
  competencia: string;
  palabra: string;
  significado: string;
}

export interface Competencia {
  competencia: string;
  palabras: Palabra[];
}

// === API Service ===
@Injectable({ providedIn: 'root' })
export class EntrenamientoApi {
  private http = inject(HttpClient);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  // 👇 Se usa "activities" porque en tu environment el puerto 8004 está bajo esa clave
  private readonly BASE = `${this.services.activities}/api/v1/glosario`;

  private headers(): HttpHeaders {
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('token') : null;
    let headers = new HttpHeaders({
      'Content-Type': 'application/json',
      Accept: 'application/json',
    });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  /**
   * 🔹 Obtener árbol completo de competencias con palabras
   * GET /api/v1/glosario/tree
   */
  async getCompetencias(): Promise<Competencia[]> {
    return await firstValueFrom(
      this.http.get<Competencia[]>(`${this.BASE}/tree`, {
        headers: this.headers(),
      })
    );
  }

  /**
   * 🔹 Obtener palabras por competencia
   * GET /api/v1/glosario/{competencia}
   */
  async getPalabrasPorCompetencia(competencia: string): Promise<Competencia> {
    return await firstValueFrom(
      this.http.get<Competencia>(
        `${this.BASE}/${encodeURIComponent(competencia)}`,
        { headers: this.headers() }
      )
    );
  }
}
