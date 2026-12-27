"""Generador de muestras ficticias de certificados (ES/EN, Light/Dark, múltiples disciplinas)."""

import json
import os
from datetime import datetime, timezone

from app.models.certificate import Certificate, CertificateCredential
from app.services.html_renderer import render_certificate_html
from app.services.pdf_generator import generate_certificate_pdf_bytes

SAMPLES = [
    {
        "filename": "sample_ai_es_light",
        "student_name": "Sofía Valentina Mendoza",
        "course_name": "Arquitectura de Sistemas de Inteligencia Artificial",
        "certificate_type": "achievement",
        "discipline": "Inteligencia Artificial",
        "difficulty_level": "Avanzado",
        "language": "es",
        "theme": "light",
        "evaluation_score": 94.0,
        "duration_hours": 32.0,
        "competencies": ["Evaluación de modelos LLM", "RAG determinista", "Seguridad de prompts"],
    },
    {
        "filename": "sample_physics_en_dark",
        "student_name": "Dr. Henrik Lindqvist-Ōsaka",
        "course_name": "Quantum Mechanics & Computational Electrodynamics",
        "certificate_type": "mastery",
        "discipline": "Physics",
        "difficulty_level": "Mastery",
        "language": "en",
        "theme": "dark",
        "evaluation_score": 97.5,
        "duration_hours": 45.0,
        "competencies": ["Wavefunction modeling", "Numerical PDEs"],
    },
]


def main() -> None:
    out_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "demo_samples")
    os.makedirs(out_dir, exist_ok=True)
    now = datetime.now(timezone.utc)
    for idx, item in enumerate(SAMPLES, start=1):
        code = f"CERT-DEMO-000{idx}"
        cert = Certificate(
            id=idx,
            user_ref="demo-fictional",
            student_name=item["student_name"],
            course_name=item["course_name"],
            certificate_code=code,
            issued_at=now,
        )
        cred = CertificateCredential(
            certificate_id=idx,
            certificate_code=code,
            certificate_type=item["certificate_type"],
            discipline=item["discipline"],
            difficulty_level=item["difficulty_level"],
            language=item["language"],
            evaluation_score=item["evaluation_score"],
            duration_hours=item["duration_hours"],
            competencies_json=json.dumps(item["competencies"], ensure_ascii=False),
            integrity_sha256="a" * 64,
        )
        html_out = render_certificate_html(cert, credential=cred, lang=item["language"], theme=item["theme"])
        pdf_out = generate_certificate_pdf_bytes(cert, credential=cred, lang=item["language"], theme=item["theme"])
        with open(os.path.join(out_dir, f"{item['filename']}.html"), "w", encoding="utf-8") as fh:
            fh.write(html_out)
        with open(os.path.join(out_dir, f"{item['filename']}.pdf"), "wb") as fp:
            fp.write(pdf_out)
    print(f"Muestras generadas en {out_dir}")


if __name__ == "__main__":
    main()
