"""Repositorios de perfiles, escenarios diagnósticos, consentimientos, solicitudes ARCO y auditoría."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.models.profile import (
    ConsentRecord,
    DiagnosticScenarioRecord,
    DSARRequestRecord,
    LearnerProfileRecord,
    OutboxEventRecord,
    PrivacyAuditLogRecord,
)


class ProfileRepository:
    @staticmethod
    def get_by_user_ref(db: Session, user_ref: str) -> LearnerProfileRecord | None:
        return db.scalar(
            select(LearnerProfileRecord)
            .options(joinedload(LearnerProfileRecord.scenarios))
            .where(LearnerProfileRecord.user_ref == user_ref)
        )

    @staticmethod
    def replace_scenarios(record: LearnerProfileRecord, scenarios_data: list[dict]) -> None:
        record.scenarios.clear()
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

    @staticmethod
    def add(db: Session, record: LearnerProfileRecord) -> LearnerProfileRecord:
        db.add(record)
        db.flush()
        return record

    @staticmethod
    def delete_for_user(db: Session, user_ref: str) -> bool:
        record = db.scalar(select(LearnerProfileRecord).where(LearnerProfileRecord.user_ref == user_ref))
        if record is None:
            return False
        db.delete(record)
        return True


class OutboxRepository:
    @staticmethod
    def add(db: Session, *, event_type: str, aggregate_id: str, payload: dict, status: str, trace_id: str | None):
        event = OutboxEventRecord(
            event_type=event_type, aggregate_id=aggregate_id, payload=payload, status=status, trace_id=trace_id
        )
        db.add(event)
        return event

    @staticmethod
    def pending(db: Session, *, event_type: str, limit: int) -> list[OutboxEventRecord]:
        return list(
            db.scalars(
                select(OutboxEventRecord)
                .where(OutboxEventRecord.event_type == event_type, OutboxEventRecord.status == "pending")
                .order_by(OutboxEventRecord.created_at)
                .limit(limit)
            )
        )

    @staticmethod
    def delete_user_payloads(db: Session, user_ref: str, *, keep_prefix: str = "privacy.") -> int:
        """Borra eventos con datos del usuario; conserva los de privacidad (registran la propia solicitud)."""
        return db.execute(
            delete(OutboxEventRecord).where(
                OutboxEventRecord.aggregate_id == user_ref,
                OutboxEventRecord.event_type.not_like(f"{keep_prefix}%"),
            )
        ).rowcount


class ConsentRepository:
    @staticmethod
    def active(db: Session, user_ref: str, *, policy_version: str | None = None) -> list[ConsentRecord]:
        query = select(ConsentRecord).where(ConsentRecord.user_ref == user_ref, ConsentRecord.status == "granted")
        if policy_version is not None:
            query = query.where(ConsentRecord.policy_version == policy_version)
        return list(db.scalars(query.order_by(ConsentRecord.granted_at.desc())))

    @staticmethod
    def history(db: Session, user_ref: str) -> list[ConsentRecord]:
        return list(
            db.scalars(
                select(ConsentRecord).where(ConsentRecord.user_ref == user_ref).order_by(ConsentRecord.granted_at.desc())
            )
        )


class DSARRepository:
    @staticmethod
    def for_user(db: Session, user_ref: str) -> list[DSARRequestRecord]:
        return list(
            db.scalars(
                select(DSARRequestRecord)
                .where(DSARRequestRecord.user_ref == user_ref)
                .order_by(DSARRequestRecord.requested_at.desc())
            )
        )


class AuditRepository:
    @staticmethod
    def add(db: Session, *, actor_ref_hash: str, action: str, resource_type: str, trace_id: str | None) -> None:
        db.add(
            PrivacyAuditLogRecord(
                actor_ref_hash=actor_ref_hash, action=action, resource_type=resource_type, trace_id=trace_id
            )
        )
