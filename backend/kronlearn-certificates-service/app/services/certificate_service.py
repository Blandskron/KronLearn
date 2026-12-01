# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.repositories.certificate_repo import create_certificate, get_by_code
from app.schemas.certificate import CertificateCreate
from app.models.certificate import Certificate
from app.services.html_renderer import render_certificate_html
from app.services.pdf_generator import generate_certificate_pdf


def issue_certificate(db: Session, payload: CertificateCreate, user_ref: str) -> Certificate:
    """Crea un nuevo certificado y lo guarda en base de datos."""
    return create_certificate(db, payload, user_ref=user_ref)


def get_certificate_html(db: Session, code: str) -> str:
    """Devuelve el HTML renderizado de un certificado."""
    cert = get_by_code(db, code)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado no encontrado")
    return render_certificate_html(cert)


def verify_certificate(db: Session, code: str) -> Certificate:
    """Verifica existencia del certificado."""
    cert = get_by_code(db, code)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado no encontrado")
    return cert


def download_certificate_pdf(db: Session, code: str) -> StreamingResponse:
    """Genera el PDF del certificado a partir del HTML."""
    cert = get_by_code(db, code)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado no encontrado")
    return generate_certificate_pdf(cert)
