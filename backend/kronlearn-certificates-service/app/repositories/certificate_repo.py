from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models.certificate import Certificate
from app.schemas.certificate import CertificateCreate
import uuid
from datetime import datetime, timezone


def _gen_code(prefix: str = "CERT") -> str:
    """Genera un código único seguro."""
    year = datetime.now(timezone.utc).year
    suffix = uuid.uuid4().hex[:10].upper()
    return f"{prefix}-{year}-{suffix}"


def create_certificate(db: Session, data: CertificateCreate, user_ref: str) -> Certificate:
    """
    Genera y guarda un certificado único asociado a un usuario.
    """
    for _ in range(10):
        code = _gen_code()
        cert = Certificate(
            user_ref=user_ref,
            student_name=data.student_name.strip(),
            course_name=data.course_name.strip(),
            certificate_code=code,
        )
        db.add(cert)
        try:
            db.commit()
            db.refresh(cert)
            return cert
        except IntegrityError:
            db.rollback()
    raise RuntimeError("No se pudo generar un código único para el certificado.")


def get_by_code(db: Session, code: str) -> Certificate | None:
    """Obtiene un certificado por su código único."""
    return (
        db.query(Certificate)
        .filter(Certificate.certificate_code == code.strip())
        .first()
    )


def update_verify_url(db: Session, cert: Certificate, verify_url: str) -> Certificate:
    """Actualiza la URL pública o de verificación."""
    cert.pdf_url = verify_url
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return cert
