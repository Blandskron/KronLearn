"""Repositorio de Evaluaciones y Debates Comunitarios."""

from sqlalchemy.orm import Session, joinedload

from app.models.evaluation import (
    DebateAnswerRecord,
    DebatePromptRecord,
    EvaluationAppealRecord,
    EvaluationRecord,
)


class EvaluationRepository:
    @staticmethod
    def save_evaluation(
        db: Session,
        user_ref: str,
        course_id: str,
        module_id: str,
        level_id: str,
        rubric_id: str,
        overall_score: float,
        objective_met: bool,
        signal_payload: dict,
    ) -> EvaluationRecord:
        row = EvaluationRecord(
            user_ref=user_ref,
            course_id=course_id,
            module_id=module_id,
            level_id=level_id,
            rubric_id=rubric_id,
            overall_score=overall_score,
            objective_met=objective_met,
            signal_payload=signal_payload,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def list_user_evaluations(db: Session, user_ref: str) -> list[EvaluationRecord]:
        return (
            db.query(EvaluationRecord)
            .filter(EvaluationRecord.user_ref == user_ref)
            .order_by(EvaluationRecord.evaluated_at.desc())
            .all()
        )

    @staticmethod
    def get_active_debate(db: Session, topic: str | None = None) -> DebatePromptRecord | None:
        query = db.query(DebatePromptRecord).options(joinedload(DebatePromptRecord.answers)).filter(
            DebatePromptRecord.active.is_(True)
        )
        if topic:
            query = query.filter(DebatePromptRecord.topic.ilike(f"%{topic}%"))
        return query.order_by(DebatePromptRecord.created_at.desc()).first()

    @staticmethod
    def create_debate(db: Session, topic: str, question_text: str) -> DebatePromptRecord:
        row = DebatePromptRecord(topic=topic, question_text=question_text, active=True)
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def add_debate_answer(
        db: Session, prompt_id: str, user_ref: str, author_name: str, content: str
    ) -> DebateAnswerRecord:
        ans = DebateAnswerRecord(
            prompt_id=prompt_id,
            user_ref=user_ref,
            author_name=author_name,
            content=content,
        )
        db.add(ans)
        db.commit()
        db.refresh(ans)
        return ans

    @staticmethod
    def get_evaluation_by_id(db: Session, evaluation_id: str) -> EvaluationRecord | None:
        return db.query(EvaluationRecord).filter(EvaluationRecord.id == evaluation_id).first()

    @staticmethod
    def save_appeal(db: Session, user_ref: str, evaluation_id: str, reason: str) -> EvaluationAppealRecord:
        appeal = EvaluationAppealRecord(
            user_ref=user_ref,
            evaluation_id=evaluation_id,
            reason=reason,
            status="queued_for_human_review",
        )
        db.add(appeal)
        db.commit()
        db.refresh(appeal)
        return appeal
