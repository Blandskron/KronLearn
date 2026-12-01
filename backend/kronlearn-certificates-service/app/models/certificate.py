from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime
from app.core.database import Base


class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)
    user_ref = Column(String, nullable=False, index=True)
    student_name = Column(String(255), nullable=False, index=True)
    course_name = Column(String(255), nullable=False, index=True)
    certificate_code = Column(String(64), unique=True, nullable=False, index=True)
    issued_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    pdf_url = Column(String(512), nullable=True)
