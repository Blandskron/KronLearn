"""Acceso a datos de puntos: saldo bloqueado por fila, ledger e historial."""

from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.gamification import PointsTransaction, UserPoints


def _dialect_insert(db: Session):
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    elif dialect == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    else:  # pragma: no cover - el servicio solo soporta PostgreSQL (prod) y SQLite (pruebas)
        raise NotImplementedError(f"Dialecto no soportado: {dialect}")
    return insert


class PointsRepository:
    @staticmethod
    def get_user_points(db: Session, user_ref: str) -> UserPoints | None:
        return db.execute(select(UserPoints).where(UserPoints.user_ref == user_ref)).scalar_one_or_none()

    @staticmethod
    def lock_balance(db: Session, user_ref: str) -> int:
        """Garantiza la fila del usuario y la bloquea hasta el fin de la transacción (FOR UPDATE en PostgreSQL)."""
        insert = _dialect_insert(db)
        db.execute(
            insert(UserPoints)
            .values(user_ref=user_ref, total_points=0, last_updated=func.now())
            .on_conflict_do_nothing(index_elements=["user_ref"])
        )
        return db.execute(
            select(UserPoints.total_points).where(UserPoints.user_ref == user_ref).with_for_update()
        ).scalar_one()

    @staticmethod
    def set_balance(db: Session, user_ref: str, total_points: int) -> None:
        db.execute(
            update(UserPoints)
            .where(UserPoints.user_ref == user_ref)
            .values(total_points=total_points, last_updated=func.now())
        )

    @staticmethod
    def add_transaction(db: Session, transaction: PointsTransaction) -> PointsTransaction:
        db.add(transaction)
        db.flush()
        return transaction

    @staticmethod
    def find_transaction(
        db: Session, *, issuer_service: str, user_ref: str, idempotency_key: str
    ) -> PointsTransaction | None:
        return db.execute(
            select(PointsTransaction).where(
                PointsTransaction.issuer_service == issuer_service,
                PointsTransaction.user_ref == user_ref,
                PointsTransaction.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()

    @staticmethod
    def list_transactions(db: Session, user_ref: str, *, limit: int, offset: int) -> list[PointsTransaction]:
        return list(
            db.execute(
                select(PointsTransaction)
                .where(PointsTransaction.user_ref == user_ref)
                .order_by(PointsTransaction.created_at.desc(), PointsTransaction.id.desc())
                .offset(offset)
                .limit(limit)
            ).scalars()
        )

    @staticmethod
    def ranking_page(db: Session, *, limit: int, offset: int) -> list[tuple[int, str, int]]:
        """(posición, user_ref, puntos) con ranking de competición: los empates comparten posición (1, 1, 3).

        Dentro de un empate el orden de lista es user_ref ascendente (determinista, índice ix_user_points_ranking).
        """
        position = func.rank().over(order_by=UserPoints.total_points.desc()).label("position")
        rows = db.execute(
            select(position, UserPoints.user_ref, UserPoints.total_points)
            .where(UserPoints.hidden_from_leaderboard.is_(False))
            .order_by(UserPoints.total_points.desc(), UserPoints.user_ref.asc())
            .offset(offset)
            .limit(limit)
        ).all()
        return [(int(r.position), r.user_ref, r.total_points) for r in rows]

    @staticmethod
    def position_of(db: Session, total_points: int) -> int:
        """Posición de competición para un saldo: 1 + usuarios visibles con más puntos.

        Los usuarios ocultos no cuentan: así sus posiciones no dejan huecos que revelen su presencia.
        """
        ahead = db.execute(
            select(func.count())
            .select_from(UserPoints)
            .where(UserPoints.total_points > total_points, UserPoints.hidden_from_leaderboard.is_(False))
        ).scalar_one()
        return int(ahead) + 1

    @staticmethod
    def issued_since(db: Session, *, user_ref: str, issuer_service: str, since: datetime) -> int:
        """XP positivos aplicados por un emisor a un usuario desde ``since`` (para el tope diario)."""
        return int(
            db.execute(
                select(func.coalesce(func.sum(PointsTransaction.delta_applied), 0)).where(
                    PointsTransaction.user_ref == user_ref,
                    PointsTransaction.issuer_service == issuer_service,
                    PointsTransaction.delta_applied > 0,
                    PointsTransaction.created_at >= since,
                )
            ).scalar_one()
        )

    @staticmethod
    def set_hidden(db: Session, user_ref: str, hidden: bool) -> None:
        db.execute(update(UserPoints).where(UserPoints.user_ref == user_ref).values(hidden_from_leaderboard=hidden))
