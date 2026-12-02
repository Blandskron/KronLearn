from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class CertificateBase(BaseModel):
    student_name: str = Field(..., min_length=2, max_length=255)
    course_name: str = Field(..., min_length=2, max_length=255)

class CertificateCreate(CertificateBase):
    pass

class CertificatePublic(CertificateBase):
    id: int
    certificate_code: str
    issued_at: datetime
    pdf_url: str | None = None

    model_config = ConfigDict(from_attributes=True)
