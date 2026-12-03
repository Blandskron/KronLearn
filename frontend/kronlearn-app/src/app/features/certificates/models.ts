export type CertificateType = 'completion' | 'achievement' | 'competency' | 'mastery';

export interface CertificateIssueDto {
  user_ref?: string;
  student_name: string;
  course_name: string;
  certificate_type?: CertificateType;
  discipline?: string;
  difficulty_level?: string;
  language?: 'es' | 'en';
  course_id?: string;
  rubric_id?: string;
  evaluation_score?: number | null;
  duration_hours?: number | null;
  competencies?: string[];
  idempotency_key?: string;
}

export interface CertificatePublic {
  id: number;
  user_ref?: string | null;
  student_name: string;
  course_name: string;
  certificate_code: string;
  issued_at: string;
  pdf_url?: string | null;
  valid?: boolean;
  status?: 'valid' | 'revoked' | 'expired' | 'redacted' | string;
  certificate_type?: CertificateType | string;
  issuer_name?: string;
  discipline?: string | null;
  difficulty_level?: string | null;
  language?: 'es' | 'en' | string;
  course_id?: string | null;
  template_version?: string;
  integrity_sha256?: string | null;
  revoked_at?: string | null;
  revocation_reason?: string | null;
}

export interface CertificateIntegrityResponse {
  certificate_code: string;
  status: string;
  integrity_sha256: string | null;
  pdf_sha256: string | null;
  snapshot_verified: boolean;
  signature_verified: boolean;
  verification_mode: string;
}

export type CertificateVerifyResponse = CertificatePublic;
