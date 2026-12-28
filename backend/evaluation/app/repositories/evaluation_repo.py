"""Repositorio de Evaluaciones, Apelaciones, Peer Reviews y Debates Comunitarios."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.models.evaluation import (
    DebateAnswerRecord,
    DebatePromptRecord,
    EvaluationAppealRecord,
    EvaluationRecord,
    PeerReviewRecord,
)


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class EvaluationRepository:
    @staticmethod
    def save_evaluation(
        db: Session,
        user_ref: str,
        course_id: str,
        module_id: str,
        level_id: str,
        rubric_id: str | None,
        overall_score: float,
        objective_met: bool,
        signal_payload: dict,
        evaluation_id: str | None = None,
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
        if evaluation_id:
            row.id = evaluation_id
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def list_user_evaluations(
        db: Session, user_ref: str, *, limit: int = 20, offset: int = 0
    ) -> list[EvaluationRecord]:
        return (
            db.query(EvaluationRecord)
            .filter(EvaluationRecord.user_ref == user_ref)
            .order_by(EvaluationRecord.evaluated_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def list_all_user_evaluations(db: Session, user_ref: str, max_rows: int = 500) -> list[EvaluationRecord]:
        return (
            db.query(EvaluationRecord)
            .filter(EvaluationRecord.user_ref == user_ref)
            .order_by(EvaluationRecord.evaluated_at.desc())
            .limit(max_rows)
            .all()
        )

    @staticmethod
    def get_active_debate(db: Session, topic: str | None = None) -> DebatePromptRecord | None:
        query = db.query(DebatePromptRecord).options(joinedload(DebatePromptRecord.answers)).filter(
            DebatePromptRecord.active.is_(True)
        )
        if topic:
            query = query.filter(DebatePromptRecord.topic.ilike(f"%{_escape_like(topic)}%", escape="\\"))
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

    @staticmethod
    def list_appeals(
        db: Session,
        *,
        user_ref: str | None = None,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[EvaluationAppealRecord]:
        q = db.query(EvaluationAppealRecord)
        if user_ref:
            q = q.filter(EvaluationAppealRecord.user_ref == user_ref)
        if status:
            q = q.filter(EvaluationAppealRecord.status == status)
        return q.order_by(EvaluationAppealRecord.created_at.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def get_appeal_by_id(db: Session, appeal_id: str) -> EvaluationAppealRecord | None:
        return db.query(EvaluationAppealRecord).filter(EvaluationAppealRecord.id == appeal_id).first()

    @staticmethod
    def resolve_appeal(
        db: Session,
        appeal_id: str,
        *,
        reviewer_ref: str,
        status: str,
        resolution_note: str | None = None,
    ) -> EvaluationAppealRecord | None:
        appeal = EvaluationRepository.get_appeal_by_id(db, appeal_id)
        if not appeal:
            return None
        appeal.status = status
        appeal.reviewer_ref = reviewer_ref
        appeal.resolution_note = resolution_note
        appeal.resolved_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(appeal)
        return appeal

    @staticmethod
    def save_peer_review(
        db: Session,
        evaluation_id: str,
        reviewer_ref: str,
        clarity_score: float,
        depth_score: float,
        overall_score: float,
        feedback: str,
    ) -> PeerReviewRecord:
        row = PeerReviewRecord(
            evaluation_id=evaluation_id,
            reviewer_ref=reviewer_ref,
            clarity_score=clarity_score,
            depth_score=depth_score,
            overall_score=overall_score,
            feedback=feedback,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def list_peer_reviews(
        db: Session,
        *,
        evaluation_id: str | None = None,
        reviewer_ref: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[PeerReviewRecord]:
        q = db.query(PeerReviewRecord)
        if evaluation_id:
            q = q.filter(PeerReviewRecord.evaluation_id == evaluation_id)
        if reviewer_ref:
            q = q.filter(PeerReviewRecord.reviewer_ref == reviewer_ref)
        return q.order_by(PeerReviewRecord.created_at.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def get_debate_answer_by_id(db: Session, answer_id: str) -> DebateAnswerRecord | None:
        return db.query(DebateAnswerRecord).filter(DebateAnswerRecord.id == answer_id).first()

    @staticmethod
    def delete_debate_answer(db: Session, answer_id: str) -> bool:
        row = EvaluationRepository.get_debate_answer_by_id(db, answer_id)
        if not row:
            return False
        db.delete(row)
        db.commit()
        return True

    @staticmethod
    def export_user_data(db: Session, user_ref: str) -> dict:
        evaluations = (
            db.query(EvaluationRecord)
            .filter(EvaluationRecord.user_ref == user_ref)
            .order_by(EvaluationRecord.evaluated_at.desc())
            .all()
        )
        appeals = (
            db.query(EvaluationAppealRecord)
            .filter(EvaluationAppealRecord.user_ref == user_ref)
            .order_by(EvaluationAppealRecord.created_at.desc())
            .all()
        )
        answers = (
            db.query(DebateAnswerRecord)
            .filter(DebateAnswerRecord.user_ref == user_ref)
            .order_by(DebateAnswerRecord.created_at.desc())
            .all()
        )
        peer_reviews = (
            db.query(PeerReviewRecord)
            .filter(PeerReviewRecord.reviewer_ref == user_ref)
            .order_by(PeerReviewRecord.created_at.desc())
            .all()
        )
        return {
            "user_ref": user_ref,
            "evaluations": [
                {
                    "id": e.id,
                    "course_id": e.course_id,
                    "level_id": e.level_id,
                    "overall_score": e.overall_score,
                    "objective_met": e.objective_met,
                    "evaluated_at": e.evaluated_at.isoformat(),
                }
                for e in evaluations
            ],
            "evaluation_appeals": [
                {
                    "id": a.id,
                    "evaluation_id": a.evaluation_id,
                    "reason": a.reason,
                    "status": a.status,
                    "created_at": a.created_at.isoformat(),
                }
                for a in appeals
            ],
            "debate_answers": [
                {
                    "id": d.id,
                    "prompt_id": d.prompt_id,
                    "author_name": d.author_name,
                    "content": d.content,
                    "created_at": d.created_at.isoformat(),
                }
                for d in answers
            ],
            "peer_reviews": [
                {
                    "id": p.id,
                    "evaluation_id": p.evaluation_id,
                    "overall_score": p.overall_score,
                    "feedback": p.feedback,
                    "created_at": p.created_at.isoformat(),
                }
                for p in peer_reviews
            ],
        }

    @staticmethod
    def erase_user_data(db: Session, user_ref: str) -> dict[str, int]:
        evals_del = (
            db.query(EvaluationRecord).filter(EvaluationRecord.user_ref == user_ref).delete(synchronize_session=False)
        )
        appeals_del = (
            db.query(EvaluationAppealRecord)
            .filter(EvaluationAppealRecord.user_ref == user_ref)
            .delete(synchronize_session=False)
        )
        answers_del = (
            db.query(DebateAnswerRecord)
            .filter(DebateAnswerRecord.user_ref == user_ref)
            .delete(synchronize_session=False)
        )
        peers_del = (
            db.query(PeerReviewRecord)
            .filter(PeerReviewRecord.reviewer_ref == user_ref)
            .delete(synchronize_session=False)
        )
        db.commit()
        return {
            "evaluations_deleted": int(evals_del or 0),
            "evaluation_appeals_deleted": int(appeals_del or 0),
            "debate_answers_deleted": int(answers_del or 0),
            "peer_reviews_deleted": int(peers_del or 0),
        }
