"""Repositorio único para Retos entre pares."""

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.challenge import Challenge
from app.schemas.challenge import ChallengeSendIn


class ChallengeRepository:
    @staticmethod
    def create(db: Session, challenger_ref: str, data: ChallengeSendIn) -> Challenge:
        row = Challenge(
            challenger_ref=challenger_ref,
            challenged_ref=data.challenged_ref,
            topic=data.topic,
            course_id=data.course_id,
            level_id=data.level_id,
            message=data.message,
            status="sent",
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def get_by_id(db: Session, challenge_id: str) -> Challenge | None:
        return db.query(Challenge).filter(Challenge.id == challenge_id).first()

    @staticmethod
    def update_status(db: Session, row: Challenge, new_status: str) -> Challenge:
        row.status = new_status
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def list_for_user(db: Session, user_ref: str, limit: int = 20, offset: int = 0) -> list[Challenge]:
        return (
            db.query(Challenge)
            .filter(or_(Challenge.challenger_ref == user_ref, Challenge.challenged_ref == user_ref))
            .order_by(Challenge.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
