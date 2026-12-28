"""Acceso a datos para derechos ARCO/DSAR en gamificación: exportación, supresión y ocultos."""

from datetime import date

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models.gamification import (
    PointsAwardRejection,
    PointsTransaction,
    UserBadge,
    UserPoints,
    UserStreak,
    UserStudyDay,
)

ERASED_ACTOR = "erased"


class PrivacyRepository:
    @staticmethod
    def transactions(db: Session, user_ref: str) -> list[PointsTransaction]:
        return list(
            db.execute(
                select(PointsTransaction)
                .where(PointsTransaction.user_ref == user_ref)
                .order_by(PointsTransaction.created_at, PointsTransaction.id)
            ).scalars()
        )

    @staticmethod
    def badges(db: Session, user_ref: str) -> list[UserBadge]:
        return list(db.execute(select(UserBadge).where(UserBadge.user_ref == user_ref)).scalars())

    @staticmethod
    def study_days(db: Session, user_ref: str) -> list[date]:
        return list(
            db.execute(
                select(UserStudyDay.study_date)
                .where(UserStudyDay.user_ref == user_ref)
                .order_by(UserStudyDay.study_date)
            ).scalars()
        )

    @staticmethod
    def rejections(db: Session, user_ref: str) -> list[PointsAwardRejection]:
        return list(
            db.execute(select(PointsAwardRejection).where(PointsAwardRejection.user_ref == user_ref)).scalars()
        )

    @staticmethod
    def erase(db: Session, user_ref: str) -> tuple[dict[str, int], int]:
        """Elimina todas las filas del usuario y anonimiza su rol de administrador en movimientos ajenos.

        Las insignias se borran antes que el ledger (referencian movimientos). No hace commit.
        """
        deleted: dict[str, int] = {}
        for name, model in (
            ("user_badges", UserBadge),
            ("user_study_days", UserStudyDay),
            ("user_streaks", UserStreak),
            ("points_award_rejections", PointsAwardRejection),
            ("points_transactions", PointsTransaction),
            ("user_points", UserPoints),
        ):
            deleted[name] = db.execute(delete(model).where(model.user_ref == user_ref)).rowcount or 0
        redacted = (
            db.execute(
                update(PointsTransaction)
                .where(PointsTransaction.actor_ref == user_ref)
                .values(actor_ref=ERASED_ACTOR)
            ).rowcount
            or 0
        )
        return deleted, redacted

    @staticmethod
    def hidden_user_refs(db: Session) -> list[str]:
        return list(
            db.execute(select(UserPoints.user_ref).where(UserPoints.hidden_from_leaderboard.is_(True))).scalars()
        )
