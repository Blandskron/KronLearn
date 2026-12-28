"""Acceso a datos de rachas, días de estudio e insignias."""

from datetime import date
from uuid import uuid4

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.gamification import UserBadge, UserStreak, UserStudyDay
from app.repositories.points_repository import _dialect_insert


class StreakRepository:
    @staticmethod
    def get(db: Session, user_ref: str) -> UserStreak | None:
        return db.execute(select(UserStreak).where(UserStreak.user_ref == user_ref)).scalar_one_or_none()

    @staticmethod
    def lock(db: Session, user_ref: str, *, default_timezone: str) -> UserStreak:
        """Garantiza la fila de racha y la bloquea hasta el fin de la transacción (FOR UPDATE en PostgreSQL)."""
        insert = _dialect_insert(db)
        db.execute(
            insert(UserStreak)
            .values(user_ref=user_ref, timezone=default_timezone, updated_at=func.now())
            .on_conflict_do_nothing(index_elements=["user_ref"])
        )
        return db.execute(
            select(UserStreak).where(UserStreak.user_ref == user_ref).with_for_update().execution_options(
                populate_existing=True
            )
        ).scalar_one()

    @staticmethod
    def save(
        db: Session,
        user_ref: str,
        *,
        current_streak: int,
        longest_streak: int,
        last_study_date: date | None,
        freezes_available: int,
    ) -> None:
        db.execute(
            update(UserStreak)
            .where(UserStreak.user_ref == user_ref)
            .values(
                current_streak=current_streak,
                longest_streak=longest_streak,
                last_study_date=last_study_date,
                freezes_available=freezes_available,
                updated_at=func.now(),
            )
        )

    @staticmethod
    def set_timezone(db: Session, user_ref: str, timezone_name: str) -> None:
        db.execute(
            update(UserStreak)
            .where(UserStreak.user_ref == user_ref)
            .values(timezone=timezone_name, updated_at=func.now())
        )

    @staticmethod
    def add_study_day(
        db: Session, user_ref: str, study_date: date, *, source: str, source_ref: str | None
    ) -> bool:
        """Registra el día de estudio. Devuelve True solo si el día no existía (idempotente)."""
        insert = _dialect_insert(db)
        result = db.execute(
            insert(UserStudyDay)
            .values(
                user_ref=user_ref,
                study_date=study_date,
                first_source=source,
                first_source_ref=source_ref,
                created_at=func.now(),
            )
            .on_conflict_do_nothing(index_elements=["user_ref", "study_date"])
            # RETURNING en lugar de rowcount: psycopg 3 informa rowcount -1 en INSERT ... ON CONFLICT.
            .returning(UserStudyDay.user_ref)
        )
        return result.scalar_one_or_none() is not None

    @staticmethod
    def recent_study_dates(db: Session, user_ref: str, *, limit: int) -> list[date]:
        return list(
            db.execute(
                select(UserStudyDay.study_date)
                .where(UserStudyDay.user_ref == user_ref)
                .order_by(UserStudyDay.study_date.desc())
                .limit(limit)
            ).scalars()
        )


class BadgeRepository:
    @staticmethod
    def grant(db: Session, user_ref: str, badge_code: str, *, source_transaction_id: str | None) -> bool:
        """Otorga la insignia una sola vez. Devuelve True solo si es nueva para el usuario."""
        insert = _dialect_insert(db)
        result = db.execute(
            insert(UserBadge)
            .values(
                id=str(uuid4()),
                user_ref=user_ref,
                badge_code=badge_code,
                awarded_at=func.now(),
                source_transaction_id=source_transaction_id,
            )
            .on_conflict_do_nothing(index_elements=["user_ref", "badge_code"])
            .returning(UserBadge.id)
        )
        return result.scalar_one_or_none() is not None

    @staticmethod
    def list_for_user(db: Session, user_ref: str) -> list[UserBadge]:
        return list(
            db.execute(
                select(UserBadge).where(UserBadge.user_ref == user_ref).order_by(UserBadge.awarded_at)
            ).scalars()
        )
