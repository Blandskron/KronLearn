# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Modelo ORM: UserModuleProgress
Registra el progreso del usuario en cada módulo.
"""

from sqlalchemy import Column, String, DateTime, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import Base
import uuid
import enum


class ProgressStatus(str, enum.Enum):
    """Estados posibles del progreso del módulo."""
    in_progress = "in_progress"
    completed = "completed"
    pending = "pending"


class UserModuleProgress(Base):
    __tablename__ = "user_module_progress"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_ref = Column(String, nullable=False, index=True)
    module_id = Column(UUID(as_uuid=True), ForeignKey("modules.id", ondelete="CASCADE"))
    status = Column(Enum(ProgressStatus), nullable=False, default=ProgressStatus.pending)
    last_accessed_at = Column(DateTime, nullable=True)

    # Relaciones
    module = relationship("Module", backref="user_progress")
