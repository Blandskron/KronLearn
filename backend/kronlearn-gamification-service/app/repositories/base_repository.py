from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.base_model import UserPoints


class PointsRepository:
    @staticmethod
    def get_user_points(db: Session, user_ref: str) -> UserPoints | None:
        stmt = select(UserPoints).where(UserPoints.user_ref == user_ref)
        return db.execute(stmt).scalar_one_or_none()

    @staticmethod
    def add_points(db: Session, user_ref: str, delta: int) -> UserPoints:
        row = PointsRepository.get_user_points(db, user_ref)
        if row is None:
            row = UserPoints(user_ref=user_ref, total_points=delta)
            db.add(row)
        else:
            row.total_points = (row.total_points or 0) + delta
        db.commit()
        db.refresh(row)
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
