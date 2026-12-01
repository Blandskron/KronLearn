export interface CertificateIssueDto {
  user_ref: string;        // "me" o user_ref específico
  module_id: string;       // UUID del módulo completado
  student_name: string;    // Nombre que quedará en el certificado
  course_name?: string;    // Opcional según backend, si aplica
}

export interface CertificatePublic {
  id: number;
  student_name: string;
  course_name: string;
  certificate_code: string;
  issued_at: string;       // ISO
}

export interface CertificateVerifyResponse extends CertificatePublic {}
