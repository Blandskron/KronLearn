"""Repositorio de Perfiles Universales, Escenarios Diagnósticos y Outbox."""

from sqlalchemy.orm import Session, joinedload

from app.models.profile import (
    DiagnosticScenarioRecord,
    LearnerProfileRecord,
    OutboxEventRecord,
)


class ProfileRepository:
    @staticmethod
    def get_by_user_ref(db: Session, user_ref: str) -> LearnerProfileRecord | None:
        return (
            db.query(LearnerProfileRecord)
            .options(joinedload(LearnerProfileRecord.scenarios))
            .filter(LearnerProfileRecord.user_ref == user_ref)
            .first()
        )

    @staticmethod
    def upsert_profile_with_scenarios(
        db: Session,
        user_ref: str,
        full_name: str | None,
        country: str | None,
        age: int | None,
        age_band: str,
        target_topic: str,
        prior_knowledge_level: str,
        pace: str,
        profile_payload: dict,
        scenarios_data: list[dict],
    ) -> LearnerProfileRecord:
        existing = ProfileRepository.get_by_user_ref(db, user_ref)
        if existing:
            existing.full_name = full_name or existing.full_name
            existing.country = country or existing.country
            existing.age = age
            existing.age_band = age_band
            existing.target_topic = target_topic
            existing.prior_knowledge_level = prior_knowledge_level
            existing.pace = pace
            existing.profile_payload = profile_payload
            existing.scenarios.clear()
            db.flush()
            record = existing
        else:
            record = LearnerProfileRecord(
                user_ref=user_ref,
                full_name=full_name,
                country=country,
                age=age,
                age_band=age_band,
                target_topic=target_topic,
                prior_knowledge_level=prior_knowledge_level,
                pace=pace,
                language=str(profile_payload.get("language") or "es")[:16],
                profile_payload=profile_payload,
            )
            db.add(record)
            db.flush()

        for idx, sc in enumerate(scenarios_data, start=1):
            record.scenarios.append(
                DiagnosticScenarioRecord(
                    order_index=idx,
                    title=sc["title"],
                    description=sc["description"],
                    option_a=sc["option_a"],
                    option_b=sc["option_b"],
                    option_c=sc["option_c"],
                )
            )
        db.flush()
        return record

    @staticmethod
    def update_profile_and_emit_outbox(
        db: Session,
        record: LearnerProfileRecord,
        event_type: str,
        trace_id: str | None,
        outbox_payload: dict,
    ) -> OutboxEventRecord:
        event = OutboxEventRecord(
            event_type=event_type,
            aggregate_id=record.user_ref,
            trace_id=trace_id,
            payload=outbox_payload,
            status="pending",
        )
        db.add(event)
        db.commit()
        db.refresh(record)
        db.refresh(event)
        return event

    @staticmethod
    def list_pending_outbox(db: Session, limit: int = 50, offset: int = 0) -> list[OutboxEventRecord]:
        return (
            db.query(OutboxEventRecord)
            .filter(OutboxEventRecord.status == "pending")
            .order_by(OutboxEventRecord.created_at.asc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def ack_outbox_event(db: Session, event_id: str, new_status: str = "processed") -> OutboxEventRecord | None:
        event = db.query(OutboxEventRecord).filter(OutboxEventRecord.id == event_id).first()
        if not event:
            return None
        event.status = new_status
        db.commit()
        db.refresh(event)
        return event
