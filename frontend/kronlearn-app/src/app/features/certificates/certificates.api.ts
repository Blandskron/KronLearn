import { inject, Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { Observable } from 'rxjs';
import { CertificateIssueDto, CertificatePublic, CertificateVerifyResponse } from './models';
import { tokenStore } from '../../core/auth/token.store';

@Injectable({ providedIn: 'root' })
export class CertificatesApi {
  private http = inject(HttpClient);
  private endpoints = inject(ENV_SERVICES);
  private base = `${this.endpoints.certificates}/certificates`;
  private tokens = tokenStore();

  private get headers() {
    const token = this.tokens.accessToken();
    return new HttpHeaders({
      Authorization: token ? `Bearer ${token}` : '',
    });
  }

  /** 🎓 Emitir nuevo certificado */
  issue(dto: CertificateIssueDto): Observable<CertificatePublic> {
    return this.http.post<CertificatePublic>(`${this.base}/`, dto, { headers: this.headers });
  }

  /** 🔍 Verificar un certificado específico */
  verify(code: string): Observable<CertificateVerifyResponse> {
    return this.http.get<CertificateVerifyResponse>(`${this.base}/${code}`, { headers: this.headers });
  }

  /** 🌐 Obtener HTML del certificado */
  html(code: string): Observable<string> {
    return this.http.get(`${this.base}/${code}/html`, { responseType: 'text', headers: this.headers });
  }

  /** 📄 Descargar certificado en PDF */
  download(code: string): Observable<Blob> {
    return this.http.get(`${this.base}/${code}/download`, { responseType: 'blob', headers: this.headers });
  }

  /** 👤 Obtener todos los certificados del usuario autenticado */
  getByUser(): Observable<CertificatePublic[]> {
    return this.http.get<CertificatePublic[]>(`${this.base}/me`, { headers: this.headers });
  }
}
