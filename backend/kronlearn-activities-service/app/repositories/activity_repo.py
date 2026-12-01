"""Repositorio de Actividades, Progreso y Glosario."""

from typing import Any

from sqlalchemy.orm import Session

from app.models.activity import Activity, GlossaryTerm, UserActivityProgress
from app.schemas.activity import ActivityCreate, GlossaryTermCreate


class ActivityRepository:
    @staticmethod
    def create(db: Session, data: ActivityCreate) -> Activity:
        activity = Activity(
            level_id=data.level_id,
            course_id=data.course_id,
            topic=data.topic,
            title=data.title,
            kind=data.kind,
            instructions=data.instructions,
            content_markdown=data.content_markdown,
            estimated_minutes=data.estimated_minutes,
            extra_metadata=data.metadata,
        )
        db.add(activity)
        db.commit()
        db.refresh(activity)
        return activity

    @staticmethod
    def get_by_id(db: Session, activity_id: str) -> Activity | None:
        return db.query(Activity).filter(Activity.id == activity_id).first()

    @staticmethod
    def list_by_level(db: Session, level_id: str) -> list[Activity]:
        return db.query(Activity).filter(Activity.level_id == level_id).all()

    @staticmethod
    def upsert_progress(
        db: Session,
        user_ref: str,
        activity_id: str,
        progress_ratio: float,
        artifacts: dict[str, Any],
        notes: str | None,
    ) -> UserActivityProgress:
        existing = (
            db.query(UserActivityProgress)
            .filter(
                UserActivityProgress.user_ref == user_ref,
                UserActivityProgress.activity_id == activity_id,
            )
            .first()
        )
        if existing:
            existing.progress_ratio = progress_ratio
            existing.artifacts = artifacts
            existing.notes = notes
            db.commit()
            db.refresh(existing)
            return existing

        row = UserActivityProgress(
            user_ref=user_ref,
            activity_id=activity_id,
            progress_ratio=progress_ratio,
            artifacts=artifacts,
            notes=notes,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row


class GlossaryRepository:
    @staticmethod
    def create_term(db: Session, data: GlossaryTermCreate) -> GlossaryTerm:
        row = GlossaryTerm(
            course_id=data.course_id,
            topic=data.topic,
            term=data.term,
            definition=data.definition,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def get_all(db: Session) -> list[GlossaryTerm]:
        return db.query(GlossaryTerm).order_by(GlossaryTerm.topic, GlossaryTerm.term).all()

    @staticmethod
    def get_by_topic(db: Session, topic: str) -> list[GlossaryTerm]:
        return (
            db.query(GlossaryTerm)
            .filter(GlossaryTerm.topic.ilike(f"%{topic}%"))
            .order_by(GlossaryTerm.term)
            .all()
        )
