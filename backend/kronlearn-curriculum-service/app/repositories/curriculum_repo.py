"""Repositorio de Cursos Diseñados, Revisiones y QuickTraining."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.curriculum import CourseBlueprintRecord, CurriculumReviewRecord, QuickTrainingRecord
from app.schemas.curriculum import QuickTrainingCreate


class CurriculumRepository:
    @staticmethod
    def save_blueprint(
        db: Session, user_ref: str, profile_id: str, topic: str, title: str, payload: dict
    ) -> CourseBlueprintRecord:
        row = CourseBlueprintRecord(
            user_ref=user_ref,
            profile_id=profile_id,
            topic=topic,
            title=title,
            blueprint_payload=payload,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def list_user_blueprints(db: Session, user_ref: str, limit: int = 20, offset: int = 0) -> list[CourseBlueprintRecord]:
        return (
            db.query(CourseBlueprintRecord)
            .filter(CourseBlueprintRecord.user_ref == user_ref)
            .order_by(CourseBlueprintRecord.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def save_review(
        db: Session,
        level_id: str,
        user_ref: str,
        decision: str,
        reviewer_note: str | None,
        ai_feedback: dict,
    ) -> CurriculumReviewRecord:
        row = CurriculumReviewRecord(
            level_id=level_id,
            user_ref=user_ref,
            decision=decision,
            reviewer_note=reviewer_note,
            ai_feedback=ai_feedback,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row


class QuickTrainingRepository:
    @staticmethod
    def list_active(
        db: Session, topic: str | None = None, limit: int = 20, offset: int = 0
    ) -> list[QuickTrainingRecord]:
        q = db.query(QuickTrainingRecord).filter(QuickTrainingRecord.active.is_(True))
        if topic:
            q = q.filter(QuickTrainingRecord.topic.ilike(f"%{topic}%"))
        return q.order_by(QuickTrainingRecord.created_at.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def get_random_active(db: Session, topic: str | None = None) -> QuickTrainingRecord | None:
        q = db.query(QuickTrainingRecord).filter(QuickTrainingRecord.active.is_(True))
        if topic:
            q = q.filter(QuickTrainingRecord.topic.ilike(f"%{topic}%"))
        return q.order_by(func.random()).first()

    @staticmethod
    def get_by_id(db: Session, training_id: str) -> QuickTrainingRecord | None:
        return (
            db.query(QuickTrainingRecord)
            .filter(QuickTrainingRecord.id == training_id, QuickTrainingRecord.active.is_(True))
            .first()
        )

    @staticmethod
    def create(db: Session, data: QuickTrainingCreate) -> QuickTrainingRecord:
        row = QuickTrainingRecord(
            topic=data.topic,
            title=data.title,
            question=data.question,
            option_a=data.option_a,
            option_b=data.option_b,
            option_c=data.option_c,
            option_d=data.option_d,
            correct_option=data.correct_option,
            active=True,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row
