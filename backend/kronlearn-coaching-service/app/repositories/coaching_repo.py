"""Repositorio con commit explícito para contexto conversacional e interacciones COACHING."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.coaching import CoachingConversationTurn, CoachingInteraction, CoachingUserContext


class CoachingRepository:
    @staticmethod
    def get_or_create_context(
        db: Session, user_ref: str, display_name: str | None = None, topic: str | None = None
    ) -> tuple[CoachingUserContext, bool]:
        ctx = db.query(CoachingUserContext).filter(CoachingUserContext.user_ref == user_ref).first()
        if ctx:
            changed = False
            if display_name and ctx.display_name != display_name:
                ctx.display_name = display_name
                changed = True
            if topic and ctx.current_topic != topic:
                ctx.current_topic = topic
                changed = True
            if changed:
                db.commit()
                db.refresh(ctx)
            return ctx, False

        ctx = CoachingUserContext(
            user_ref=user_ref,
            display_name=display_name or "Estudiante",
            current_topic=topic or "Aprendizaje General",
        )
        db.add(ctx)
        try:
            db.commit()
            db.refresh(ctx)
            return ctx, True
        except IntegrityError:
            db.rollback()
            existing = db.query(CoachingUserContext).filter(CoachingUserContext.user_ref == user_ref).first()
            if existing is None:
                raise
            return existing, False

    @staticmethod
    def append_turn_and_update_context(
        db: Session,
        ctx: CoachingUserContext,
        role: str,
        content: str,
        emotion: str,
        key_points: list[str] | None = None,
    ) -> CoachingConversationTurn:
        turn = CoachingConversationTurn(
            context_id=ctx.id,
            role=role,
            content=content,
            emotion=emotion,
        )
        ctx.emotional_state = emotion
        if key_points is not None:
            ctx.key_points = key_points[:5]
        db.add(turn)
        db.commit()
        db.refresh(turn)
        db.refresh(ctx)
        return turn

    @staticmethod
    def get_recent_turns(db: Session, context_id: str, limit: int = 6) -> list[CoachingConversationTurn]:
        rows = (
            db.query(CoachingConversationTurn)
            .filter(CoachingConversationTurn.context_id == context_id)
            .order_by(CoachingConversationTurn.created_at.desc())
            .limit(limit)
            .all()
        )
        return list(reversed(rows))

    @staticmethod
    def save_interaction(
        db: Session,
        user_ref: str,
        context_type: str,
        message: str,
        module_id: str | None = None,
        metadata_json: dict | None = None,
    ) -> CoachingInteraction:
        row = CoachingInteraction(
            user_ref=user_ref,
            module_id=module_id,
            context_type=context_type,
            message=message,
            metadata_json=metadata_json or {},
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def get_feedback_for_module(db: Session, user_ref: str, module_id: str) -> CoachingInteraction | None:
        return (
            db.query(CoachingInteraction)
            .filter(
                CoachingInteraction.user_ref == user_ref,
                CoachingInteraction.module_id == module_id,
                CoachingInteraction.context_type == "feedback",
            )
            .order_by(CoachingInteraction.created_at.desc())
            .first()
        )
