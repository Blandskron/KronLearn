from sqlalchemy import case, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models.base_model import UserPoints


class PointsRepository:
    @staticmethod
    def get_user_points(db: Session, user_ref: str) -> UserPoints | None:
        stmt = select(UserPoints).where(UserPoints.user_ref == user_ref)
        return db.execute(stmt).scalar_one_or_none()

    @staticmethod
    def add_points(db: Session, user_ref: str, delta: int) -> UserPoints:
        # Garantizar fila inicial de forma segura ante concurrencia
        if PointsRepository.get_user_points(db, user_ref) is None:
            try:
                db.add(UserPoints(user_ref=user_ref, total_points=0))
                db.commit()
            except IntegrityError:
                db.rollback()

        # Actualización atómica en SQL (evita lost updates y saldos negativos)
        new_total = case(
            (UserPoints.total_points + delta < 0, 0),
            else_=UserPoints.total_points + delta,
        )
        stmt = (
            update(UserPoints)
            .where(UserPoints.user_ref == user_ref)
            .values(total_points=new_total, last_updated=func.now())
        )
        db.execute(stmt)
        db.commit()
        row = PointsRepository.get_user_points(db, user_ref)
        if row is None:
            raise RuntimeError("No se pudo recuperar el registro de puntos")
        return row

    @staticmethod
    def reset_points(db: Session, user_ref: str) -> UserPoints:
        row = PointsRepository.get_user_points(db, user_ref)
        if row is None:
            row = UserPoints(user_ref=user_ref, total_points=0)
            db.add(row)
        else:
            row.total_points = 0
        db.commit()
        db.refresh(row)
        return row
