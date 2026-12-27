"""Derechos ARCO de activities: progreso en actividades y repasos de flashcards de un usuario.

Las actividades y los términos del glosario son contenido compartido y no se tocan; solo el progreso
del usuario sobre ellos.
"""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.activity import Activity, GlossaryTerm, UserActivityProgress, UserFlashcardProgress


class ActivitiesPrivacyRepository:
    @staticmethod
    def export_user_data(db: Session, user_ref: str) -> dict:
        progress = db.execute(
            select(UserActivityProgress, Activity.title)
            .join(Activity, Activity.id == UserActivityProgress.activity_id)
            .where(UserActivityProgress.user_ref == user_ref)
            .order_by(UserActivityProgress.updated_at, UserActivityProgress.id)
        ).all()
        flashcards = db.execute(
            select(UserFlashcardProgress, GlossaryTerm.term, GlossaryTerm.topic)
            .join(GlossaryTerm, GlossaryTerm.id == UserFlashcardProgress.term_id)
            .where(UserFlashcardProgress.user_ref == user_ref)
            .order_by(UserFlashcardProgress.updated_at, UserFlashcardProgress.id)
        ).all()
        return {
            "activity_progress": [
                {
                    "activity_id": p.activity_id,
                    "activity_title": title,
                    "progress_ratio": p.progress_ratio,
                    "artifacts": p.artifacts,
                    "notes": p.notes,
                    "updated_at": p.updated_at.isoformat(),
                }
                for p, title in progress
            ],
            "flashcard_reviews": [
                {
                    "term": term,
                    "topic": topic,
                    "repetitions": f.repetitions,
                    "interval_days": f.interval_days,
                    "ease_factor": f.ease_factor,
                    "next_review_at": f.next_review_at.isoformat(),
                    "updated_at": f.updated_at.isoformat(),
                }
                for f, term, topic in flashcards
            ],
        }

    @staticmethod
    def erase_user_data(db: Session, user_ref: str) -> dict[str, int]:
        """Borra el progreso del usuario sin hacer commit (lo hace el router compartido)."""
        return {
            "user_activity_progress": db.execute(
                delete(UserActivityProgress).where(UserActivityProgress.user_ref == user_ref)
            ).rowcount,
            "user_flashcard_progress": db.execute(
                delete(UserFlashcardProgress).where(UserFlashcardProgress.user_ref == user_ref)
            ).rowcount,
        }
