"""Internacionalización (i18n) para certificados KronLearn (es / en)."""

from datetime import datetime

TRANSLATIONS: dict[str, dict[str, str]] = {
    "es": {
        "brand_issuer": "KronLearn · BLANDSKRON",
        "doc_subtitle": "CREDENCIAL ACADÉMICA VERIFICABLE",
        "award_statement": "Se otorga el presente certificado a",
        "completion_lead": "por haber cumplido satisfactoriamente los requisitos académicos de",
        "achievement_lead": "por haber demostrado logro académico mediante evaluación basada en rúbricas en",
        "competency_lead": "por haber demostrado dominio práctico de las competencias evaluadas en",
        "mastery_lead": "por haber alcanzado nivel de dominio avanzado respaldado por criterios objetivos en",
        "type_completion": "Certificado de Finalización",
        "type_achievement": "Certificado de Logro Académico",
        "type_competency": "Certificado de Competencias",
        "type_mastery": "Certificado de Maestría",
        "discipline_label": "Disciplina",
        "difficulty_label": "Nivel",
        "score_label": "Resultado de evaluación",
        "competencies_label": "Competencias demostradas",
        "duration_label": "Duración respaldada",
        "issued_by_label": "Emisor",
        "issued_at_label": "Fecha de emisión",
        "credential_id_label": "ID de credencial",
        "integrity_label": "Huella SHA-256",
        "verify_label": "Verificación pública",
        "template_label": "Plantilla",
        "status_valid": "VÁLIDA",
        "status_revoked": "REVOCADA",
        "status_expired": "EXPIRADA",
        "hours_unit": "horas",
    },
    "en": {
        "brand_issuer": "KronLearn · BLANDSKRON",
        "doc_subtitle": "VERIFIABLE ACADEMIC CREDENTIAL",
        "award_statement": "This credential is awarded to",
        "completion_lead": "for successfully fulfilling the academic requirements of",
        "achievement_lead": "for demonstrating academic achievement through rubric-based assessment in",
        "competency_lead": "for demonstrating applied mastery of evaluated competencies in",
        "mastery_lead": "for achieving advanced mastery supported by objective evaluation criteria in",
        "type_completion": "Certificate of Completion",
        "type_achievement": "Certificate of Achievement",
        "type_competency": "Certificate of Competency",
        "type_mastery": "Certificate of Mastery",
        "discipline_label": "Discipline",
        "difficulty_label": "Difficulty",
        "score_label": "Assessment Score",
        "competencies_label": "Demonstrated Competencies",
        "duration_label": "Verified Duration",
        "issued_by_label": "Issuer",
        "issued_at_label": "Issue Date",
        "credential_id_label": "Credential ID",
        "integrity_label": "SHA-256 Digest",
        "verify_label": "Public Verification",
        "template_label": "Template",
        "status_valid": "VALID",
        "status_revoked": "REVOKED",
        "status_expired": "EXPIRED",
        "hours_unit": "hours",
    },
}

MONTHS_ES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


def get_locale_strings(lang: str) -> dict[str, str]:
    normalized = (lang or "es").strip().lower()[:2]
    return TRANSLATIONS.get(normalized, TRANSLATIONS["es"])


def format_regional_date(dt: datetime, lang: str) -> str:
    normalized = (lang or "es").strip().lower()[:2]
    if normalized == "en":
        return dt.strftime("%B %d, %Y")
    return f"{dt.day} de {MONTHS_ES[dt.month - 1]} de {dt.year}"
