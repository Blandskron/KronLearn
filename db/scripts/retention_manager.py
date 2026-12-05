"""Job de retención y purga automática de datos personales (GDPR Art. 5(1)(e) / Ley 21.719)."""

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, delete, inspect, select, text, update
from sqlalchemy.orm import Session

DB_ROOT = Path(__file__).resolve().parents[1]
if str(DB_ROOT) not in sys.path:
    sys.path.insert(0, str(DB_ROOT))

from models.unified_schema import (  # noqa: E402
    AITraceRecord,
    CoachingConversationTurnRecord,
    CoachingInteractionRecord,
    CurriculumReviewRecord,
    DebateAnswerRecord,
    EvaluationAppealRecord,
    OutboxEventRecord,
    PointsAwardRejectionRecord,
    PointsTransactionRecord,
    UserBadgeRecord,
    UserStudyDayRecord,
)

CONSOLIDATED_SOURCE = "consolidated"
CONSOLIDATED_ISSUER = "retention"
CONSOLIDATED_REASON = "Saldo consolidado por política de retención"


def consolidate_points_ledger(session: Session, cutoff: datetime, *, dry_run: bool = False) -> dict[str, int]:
    """Reemplaza, por usuario, los movimientos de XP anteriores a ``cutoff`` por uno consolidado.

    Conserva el invariante del ledger (suma de ``delta_applied`` = saldo) y la cadena de
    ``balance_after``: el movimiento consolidado lleva la suma de los vencidos y el saldo del último
    de ellos, con su misma fecha. Las insignias que apuntaban a un movimiento eliminado quedan con
    ``source_transaction_id`` nulo. No hace commit.
    """
    tx = PointsTransactionRecord
    candidates = session.execute(
        select(tx.user_ref).where(tx.created_at < cutoff).group_by(tx.user_ref)
    ).scalars().all()
    users_done = rows_removed = 0
    for user_ref in candidates:
        old_rows = session.execute(
            select(tx.id, tx.delta_applied, tx.balance_after, tx.created_at, tx.source)
            .where(tx.user_ref == user_ref, tx.created_at < cutoff)
            .order_by(tx.created_at, tx.id)
        ).all()
        if len(old_rows) == 1 and old_rows[0].source == CONSOLIDATED_SOURCE:
            continue  # ya consolidado en una corrida anterior
        users_done += 1
        rows_removed += len(old_rows)
        if dry_run:
            continue
        ids = [r.id for r in old_rows]
        total = sum(r.delta_applied for r in old_rows)
        last = old_rows[-1]
        session.execute(
            update(UserBadgeRecord).where(UserBadgeRecord.source_transaction_id.in_(ids)).values(source_transaction_id=None)
        )
        session.execute(delete(tx).where(tx.id.in_(ids)))
        session.add(
            tx(
                id=str(uuid4()),
                user_ref=user_ref,
                delta_requested=total,
                delta_applied=total,
                balance_after=last.balance_after,
                source=CONSOLIDATED_SOURCE,
                source_ref=None,
                reason=CONSOLIDATED_REASON,
                issuer_service=CONSOLIDATED_ISSUER,
                actor_ref=None,
                idempotency_key=f"consolidated:{last.id}",
                created_at=last.created_at,
            )
        )
        session.flush()
    return {"points_ledger_users_consolidated": users_done, "points_transactions_consolidated": rows_removed}


def purge_expired_records(
    session: Session,
    coaching_days: int = 90,
    traces_days: int = 180,
    outbox_days: int = 30,
    curriculum_reviews_days: int = 365,
    evaluation_appeals_days: int = 365,
    debate_answers_days: int = 365,
    points_ledger_days: int = 365,
    study_days_days: int = 365,
    award_rejections_days: int = 90,
    now: datetime | None = None,
    dry_run: bool = False,
) -> dict[str, int]:
    """Elimina registros expirados según la matriz de retención de KronLearn."""
    ref_now = now or datetime.now(timezone.utc)
    coaching_cutoff = ref_now - timedelta(days=coaching_days)
    traces_cutoff = ref_now - timedelta(days=traces_days)
    outbox_cutoff = ref_now - timedelta(days=outbox_days)
    reviews_cutoff = ref_now - timedelta(days=curriculum_reviews_days)
    appeals_cutoff = ref_now - timedelta(days=evaluation_appeals_days)
    debate_cutoff = ref_now - timedelta(days=debate_answers_days)
    ledger_cutoff = ref_now - timedelta(days=points_ledger_days)
    study_cutoff = (ref_now - timedelta(days=study_days_days)).date()
    rejections_cutoff = ref_now - timedelta(days=award_rejections_days)

    has_outstanding = inspect(session.get_bind()).has_table("token_blacklist_outstandingtoken")

    if dry_run:
        expired_tokens = 0
        if has_outstanding:
            expired_tokens = (
                session.execute(
                    text(
                        "SELECT COUNT(*) FROM token_blacklist_outstandingtoken WHERE expires_at < :cutoff"
                    ),
                    {"cutoff": ref_now},
                ).scalar()
                or 0
            )
        return {
            "coaching_turns_deleted": session.query(CoachingConversationTurnRecord)
            .filter(CoachingConversationTurnRecord.created_at < coaching_cutoff)
            .count(),
            "coaching_interactions_deleted": session.query(CoachingInteractionRecord)
            .filter(CoachingInteractionRecord.created_at < coaching_cutoff)
            .count(),
            "ai_traces_deleted": session.query(AITraceRecord)
            .filter(AITraceRecord.created_at < traces_cutoff)
            .count(),
            "outbox_events_deleted": session.query(OutboxEventRecord)
            .filter(OutboxEventRecord.status == "processed", OutboxEventRecord.created_at < outbox_cutoff)
            .count(),
            "curriculum_reviews_deleted": session.query(CurriculumReviewRecord)
            .filter(CurriculumReviewRecord.created_at < reviews_cutoff)
            .count(),
            "evaluation_appeals_deleted": session.query(EvaluationAppealRecord)
            .filter(
                EvaluationAppealRecord.status != "queued_for_human_review",
                EvaluationAppealRecord.created_at < appeals_cutoff,
            )
            .count(),
            "debate_answers_deleted": session.query(DebateAnswerRecord)
            .filter(DebateAnswerRecord.created_at < debate_cutoff)
            .count(),
            "expired_refresh_tokens_deleted": expired_tokens,
            **consolidate_points_ledger(session, ledger_cutoff, dry_run=True),
            "study_days_deleted": session.query(UserStudyDayRecord)
            .filter(UserStudyDayRecord.study_date < study_cutoff)
            .count(),
            "award_rejections_deleted": session.query(PointsAwardRejectionRecord)
            .filter(PointsAwardRejectionRecord.created_at < rejections_cutoff)
            .count(),
        }

    turns_res = session.execute(
        delete(CoachingConversationTurnRecord).where(CoachingConversationTurnRecord.created_at < coaching_cutoff)
    )
    inter_res = session.execute(
        delete(CoachingInteractionRecord).where(CoachingInteractionRecord.created_at < coaching_cutoff)
    )
    traces_res = session.execute(
        delete(AITraceRecord).where(AITraceRecord.created_at < traces_cutoff)
    )
    outbox_res = session.execute(
        delete(OutboxEventRecord).where(
            OutboxEventRecord.status == "processed",
            OutboxEventRecord.created_at < outbox_cutoff,
        )
    )
    reviews_res = session.execute(
        delete(CurriculumReviewRecord).where(CurriculumReviewRecord.created_at < reviews_cutoff)
    )
    appeals_res = session.execute(
        delete(EvaluationAppealRecord).where(
            EvaluationAppealRecord.status != "queued_for_human_review",
            EvaluationAppealRecord.created_at < appeals_cutoff,
        )
    )
    debates_res = session.execute(
        delete(DebateAnswerRecord).where(DebateAnswerRecord.created_at < debate_cutoff)
    )
    expired_tokens_deleted = 0
    if has_outstanding:
        if inspect(session.get_bind()).has_table("token_blacklist_blacklistedtoken"):
            session.execute(
                text(
                    "DELETE FROM token_blacklist_blacklistedtoken WHERE token_id IN "
                    "(SELECT id FROM token_blacklist_outstandingtoken WHERE expires_at < :cutoff)"
                ),
                {"cutoff": ref_now},
            )
        tok_res = session.execute(
            text("DELETE FROM token_blacklist_outstandingtoken WHERE expires_at < :cutoff"),
            {"cutoff": ref_now},
        )
        expired_tokens_deleted = tok_res.rowcount or 0
    ledger_summary = consolidate_points_ledger(session, ledger_cutoff)
    study_res = session.execute(delete(UserStudyDayRecord).where(UserStudyDayRecord.study_date < study_cutoff))
    rejections_res = session.execute(
        delete(PointsAwardRejectionRecord).where(PointsAwardRejectionRecord.created_at < rejections_cutoff)
    )
    session.commit()
    return {
        "coaching_turns_deleted": turns_res.rowcount or 0,
        "coaching_interactions_deleted": inter_res.rowcount or 0,
        "ai_traces_deleted": traces_res.rowcount or 0,
        "outbox_events_deleted": outbox_res.rowcount or 0,
        "curriculum_reviews_deleted": reviews_res.rowcount or 0,
        "evaluation_appeals_deleted": appeals_res.rowcount or 0,
        "debate_answers_deleted": debates_res.rowcount or 0,
        "expired_refresh_tokens_deleted": expired_tokens_deleted,
        **ledger_summary,
        "study_days_deleted": study_res.rowcount or 0,
        "award_rejections_deleted": rejections_res.rowcount or 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="KronLearn Data Retention Manager")
    parser.add_argument("--coaching-days", type=int, default=90)
    parser.add_argument("--traces-days", type=int, default=180)
    parser.add_argument("--outbox-days", type=int, default=30)
    parser.add_argument("--points-ledger-days", type=int, default=365)
    parser.add_argument("--study-days-days", type=int, default=365)
    parser.add_argument("--award-rejections-days", type=int, default=90)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    db_url = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/kronlearn_db")
    engine = create_engine(db_url, future=True)
    with Session(engine) as session:
        summary = purge_expired_records(
            session,
            coaching_days=args.coaching_days,
            traces_days=args.traces_days,
            outbox_days=args.outbox_days,
            points_ledger_days=args.points_ledger_days,
            study_days_days=args.study_days_days,
            award_rejections_days=args.award_rejections_days,
            dry_run=args.dry_run,
        )
    print(summary)


if __name__ == "__main__":
    main()
