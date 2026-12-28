"""Repositorio único para Retos entre pares y Puntajes de Duelo 1v1."""

from datetime import datetime

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.models.challenge import Challenge, ChallengeDuelScore
from app.schemas.challenge import ChallengeSendIn


class ChallengeRepository:
    @staticmethod
    def create(db: Session, challenger_ref: str, data: ChallengeSendIn) -> Challenge:
        row = Challenge(
            challenger_ref=challenger_ref,
            challenged_ref=data.challenged_ref,
            topic=data.topic.strip(),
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
    def find_pending_duplicate(
        db: Session,
        challenger_ref: str,
        challenged_ref: str,
        topic: str,
    ) -> Challenge | None:
        return (
            db.query(Challenge)
            .filter(
                and_(
                    Challenge.challenger_ref == challenger_ref,
                    Challenge.challenged_ref == challenged_ref,
                    Challenge.topic == topic.strip(),
                    Challenge.status == "sent",
                )
            )
            .first()
        )

    @staticmethod
    def get_by_id(db: Session, challenge_id: str, *, for_update: bool = False) -> Challenge | None:
        query = db.query(Challenge).filter(Challenge.id == challenge_id)
        if for_update and db.bind is not None and db.bind.dialect.name != "sqlite":
            query = query.with_for_update()
        return query.first()

    @staticmethod
    def update_status(db: Session, row: Challenge, new_status: str) -> Challenge:
        row.status = new_status
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def list_for_user(
        db: Session,
        user_ref: str,
        limit: int = 20,
        offset: int = 0,
        *,
        status_filter: str | None = None,
        role: str = "all",
    ) -> list[Challenge]:
        query = db.query(Challenge)
        if role == "sent":
            query = query.filter(Challenge.challenger_ref == user_ref)
        elif role == "received":
            query = query.filter(Challenge.challenged_ref == user_ref)
        else:
            query = query.filter(or_(Challenge.challenger_ref == user_ref, Challenge.challenged_ref == user_ref))

        if status_filter:
            query = query.filter(Challenge.status == status_filter)

        return query.order_by(Challenge.created_at.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def get_duel_score(db: Session, challenge_id: str, user_ref: str) -> ChallengeDuelScore | None:
        return (
            db.query(ChallengeDuelScore)
            .filter(
                and_(
                    ChallengeDuelScore.challenge_id == challenge_id,
                    ChallengeDuelScore.user_ref == user_ref,
                )
            )
            .first()
        )

    @staticmethod
    def list_duel_scores(db: Session, challenge_id: str) -> list[ChallengeDuelScore]:
        return (
            db.query(ChallengeDuelScore)
            .filter(ChallengeDuelScore.challenge_id == challenge_id)
            .order_by(ChallengeDuelScore.submitted_at.asc())
            .all()
        )

    @staticmethod
    def create_duel_score(
        db: Session,
        *,
        challenge_id: str,
        user_ref: str,
        pseudonym_handle: str,
        correct_answers: int,
        total_questions: int,
        accuracy: float,
    ) -> ChallengeDuelScore:
        row = ChallengeDuelScore(
            challenge_id=challenge_id,
            user_ref=user_ref,
            pseudonym_handle=pseudonym_handle,
            correct_answers=correct_answers,
            total_questions=total_questions,
            accuracy=accuracy,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def list_weekly_duel_scores(db: Session, since: datetime) -> list[ChallengeDuelScore]:
        return (
            db.query(ChallengeDuelScore)
            .filter(ChallengeDuelScore.submitted_at >= since)
            .order_by(ChallengeDuelScore.submitted_at.asc())
            .all()
        )

    @staticmethod
    def erase_user_data(db: Session, user_ref: str, pseudonym_ref: str) -> tuple[int, int]:
        """Anonimiza PII del usuario en challenges y challenge_duel_scores (GDPR Art. 17)."""
        challenges_rows = (
            db.query(Challenge)
            .filter(or_(Challenge.challenger_ref == user_ref, Challenge.challenged_ref == user_ref))
            .all()
        )
        for row in challenges_rows:
            if row.challenger_ref == user_ref:
                row.challenger_ref = pseudonym_ref
            if row.challenged_ref == user_ref:
                row.challenged_ref = pseudonym_ref
            row.message = None

        score_rows = db.query(ChallengeDuelScore).filter(ChallengeDuelScore.user_ref == user_ref).all()
        for score in score_rows:
            score.user_ref = pseudonym_ref

        db.commit()
        return len(challenges_rows), len(score_rows)
