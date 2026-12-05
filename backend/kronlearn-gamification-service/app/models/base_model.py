"""Modelos de gamificación. Espejo de db/models/unified_schema.py (la fuente de verdad del esquema es db/)."""

from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    false,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Base declarativa SQLAlchemy 2.0 para Gamification."""


class UserPoints(Base):
    """Saldo por usuario: proyección del ledger, se actualiza en la misma transacción que cada movimiento."""

    __tablename__ = "user_points"

    user_ref: Mapped[str] = mapped_column(String(128), primary_key=True, index=True, nullable=False)
    total_points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        server_default=func.now(),
    )
    # El usuario eligió no aparecer en el ranking público ni en la liga semanal.
    hidden_from_leaderboard: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )


Index("ix_user_points_ranking", UserPoints.total_points.desc(), UserPoints.user_ref)


class PointsTransaction(Base):
    """Movimiento inmutable de puntos (ledger)."""

    __tablename__ = "points_transactions"
    __table_args__ = (
        UniqueConstraint(
            "issuer_service", "user_ref", "idempotency_key", name="uq_points_transactions_issuer_user_key"
        ),
        CheckConstraint("balance_after >= 0", name="ck_points_transactions_balance_non_negative"),
        Index("ix_points_transactions_user_created", "user_ref", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    delta_requested: Mapped[int] = mapped_column(Integer, nullable=False)
    delta_applied: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    source_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="", server_default="")
    issuer_service: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserStreak(Base):
    """Racha por usuario. Solo cambia con eventos de estudio de servicios, nunca por declaración del cliente."""

    __tablename__ = "user_streaks"
    __table_args__ = (
        CheckConstraint("current_streak >= 0", name="ck_user_streaks_current_non_negative"),
        CheckConstraint("longest_streak >= current_streak", name="ck_user_streaks_longest_gte_current"),
        CheckConstraint("freezes_available >= 0", name="ck_user_streaks_freezes_non_negative"),
    )

    user_ref: Mapped[str] = mapped_column(String(128), primary_key=True)
    current_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    longest_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_study_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    freezes_available: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC", server_default="UTC")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserStudyDay(Base):
    """Día local con estudio registrado: evidencia de la racha."""

    __tablename__ = "user_study_days"

    user_ref: Mapped[str] = mapped_column(String(128), primary_key=True)
    study_date: Mapped[date] = mapped_column(Date, primary_key=True)
    first_source: Mapped[str] = mapped_column(String(32), nullable=False)
    first_source_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserBadge(Base):
    """Insignia obtenida (una por código y usuario) con la transacción que la originó."""

    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_ref", "badge_code", name="uq_user_badges_user_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    badge_code: Mapped[str] = mapped_column(String(64), nullable=False)
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    source_transaction_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("points_transactions.id", ondelete="SET NULL"), nullable=True
    )


class PointsAwardRejection(Base):
    """Otorgamiento interno rechazado (tope diario del emisor). Evidencia para auditoría de abuso."""

    __tablename__ = "points_award_rejections"
    __table_args__ = (
        Index("ix_points_award_rejections_issuer_created", "issuer_service", "created_at"),
        Index("ix_points_award_rejections_user", "user_ref"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    issuer_service: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reason: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
