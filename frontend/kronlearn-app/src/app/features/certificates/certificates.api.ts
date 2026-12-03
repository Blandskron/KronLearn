import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ENV_SERVICES } from '../../core/config/environment.token';
import {
  CertificateIntegrityResponse,
  CertificateIssueDto,
  CertificatePublic,
  CertificateVerifyResponse,
} from './models';

export interface CertificateRenderOptions {
  lang?: 'es' | 'en';
  theme?: 'light' | 'dark';
}

@Injectable({ providedIn: 'root' })
export class CertificatesApi {
  private readonly http = inject(HttpClient);
  private readonly endpoints = inject(ENV_SERVICES, { optional: true }) ?? environment.services;
  private readonly base = `${this.endpoints.certificates}/certificates`;

  private buildRenderParams(opts?: CertificateRenderOptions): HttpParams {
    let params = new HttpParams();
    if (opts?.lang) params = params.set('lang', opts.lang);
    if (opts?.theme) params = params.set('theme', opts.theme);
    return params;
  }

  /** Emitir nuevo certificado (admin / servicio interno). */
  issue(dto: CertificateIssueDto): Observable<CertificatePublic> {
    return this.http.post<CertificatePublic>(`${this.base}/`, dto);
  }

  /** Revocar un certificado emitido (admin / emisor). */
  revoke(code: string, reason: string): Observable<CertificatePublic> {
    return this.http.post<CertificatePublic>(`${this.base}/${encodeURIComponent(code.trim())}/revoke`, {
      reason,
    });
  }

  /** Verificar validez y metadatos públicos de un certificado. */
  verify(code: string): Observable<CertificateVerifyResponse> {
    return this.http.get<CertificateVerifyResponse>(`${this.base}/${encodeURIComponent(code.trim())}`);
  }

  /** Verificar integridad SHA-256 del snapshot inmutable y firma HMAC. */
  getIntegrity(code: string): Observable<CertificateIntegrityResponse> {
    return this.http.get<CertificateIntegrityResponse>(
      `${this.base}/${encodeURIComponent(code.trim())}/integrity`
    );
  }

  /** Obtener credencial interoperable W3C VC 2.0 / Open Badges 3.0. */
  getCredential(code: string): Observable<Record<string, unknown>> {
    return this.http.get<Record<string, unknown>>(
      `${this.base}/${encodeURIComponent(code.trim())}/credential`
    );
  }

  /** Obtener representación HTML autocontenida del certificado. */
  html(code: string, opts?: CertificateRenderOptions): Observable<string> {
    return this.http.get(`${this.base}/${encodeURIComponent(code.trim())}/html`, {
      responseType: 'text',
      params: this.buildRenderParams(opts),
    });
  }

  /** Descargar certificado oficial en PDF A4 horizontal. */
  download(code: string, opts?: CertificateRenderOptions): Observable<Blob> {
    return this.http.get(`${this.base}/${encodeURIComponent(code.trim())}/download`, {
      responseType: 'blob',
      params: this.buildRenderParams(opts),
    });
  }

  /** Obtener todos los certificados del usuario autenticado. */
  getByUser(limit = 50, offset = 0): Observable<CertificatePublic[]> {
    const params = new HttpParams().set('limit', limit).set('offset', offset);
    return this.http.get<CertificatePublic[]>(`${this.base}/me`, { params });
  }
}
