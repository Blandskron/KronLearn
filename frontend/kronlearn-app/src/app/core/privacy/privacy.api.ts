import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../config/environment.token';
import { environment } from '../../../environments/environment';

/** Catálogo cerrado de propósitos (kronlearn_shared.contracts.ConsentPurpose). */
export type ConsentPurpose = 'educational_profiling' | 'ai_external_processing' | 'affective_coaching';

export interface PrivacyNotice {
  policy_version: string;
  controller: string;
  contact_email: string | null;
  purposes: Array<{
    id: ConsentPurpose;
    title: string;
    description: string;
    legal_basis: string;
    required: boolean;
  }>;
  rights: string[];
}

export interface ConsentStatus {
  user_ref: string;
  policy_version: string;
  granted: ConsentPurpose[];
}

export interface DsarRequest {
  id: string;
  request_type: 'export' | 'delete';
  status: 'completed' | 'partial';
  requested_at: string;
  completed_at: string | null;
}

export interface ConsentRecordDto {
  id: string;
  purpose: string;
  policy_version: string;
  legal_basis: string;
  status: string;
  evidence_hash: string | null;
  granted_at: string;
  revoked_at: string | null;
}

@Injectable({ providedIn: 'root' })
export class PrivacyApiService {
  private readonly http = inject(HttpClient);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly profileBase = `${this.services.profile}/api/v1/privacy`;
  private readonly authBase = `${this.services.auth}`;

  async getNotice(): Promise<PrivacyNotice> {
    return await firstValueFrom(this.http.get<PrivacyNotice>(`${this.profileBase}/notice`));
  }

  async consentStatus(): Promise<ConsentStatus> {
    return await firstValueFrom(this.http.get<ConsentStatus>(`${this.profileBase}/consents/status`));
  }

  async listDsar(): Promise<DsarRequest[]> {
    return await firstValueFrom(this.http.get<DsarRequest[]>(`${this.profileBase}/dsar`));
  }

  async grantConsent(purpose: ConsentPurpose, policyVersion: string): Promise<ConsentRecordDto> {
    return await firstValueFrom(
      this.http.post<ConsentRecordDto>(
        `${this.profileBase}/consents`,
        { purpose, policy_version: policyVersion },
        { withCredentials: true }
      )
    );
  }

  async revokeConsent(purpose: ConsentPurpose): Promise<ConsentRecordDto> {
    return await firstValueFrom(
      this.http.post<ConsentRecordDto>(
        `${this.profileBase}/consents/revoke`,
        { purpose },
        { withCredentials: true }
      )
    );
  }

  async exportProfileData(): Promise<Record<string, unknown>> {
    return await firstValueFrom(
      this.http.get<Record<string, unknown>>(`${this.profileBase}/export`, { withCredentials: true })
    );
  }

  async exportAuthData(): Promise<Record<string, unknown>> {
    return await firstValueFrom(
      this.http.get<Record<string, unknown>>(`${this.authBase}/auth/me/export/`, { withCredentials: true })
    );
  }

  async eraseMyAccount(): Promise<void> {
    await firstValueFrom(this.http.delete(`${this.profileBase}/me`, { withCredentials: true }));
    await firstValueFrom(this.http.delete(`${this.authBase}/auth/me/`, { withCredentials: true }));
  }
}
