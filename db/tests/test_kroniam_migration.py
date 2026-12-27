"""Pruebas de integridad de usuarios y datos asociados en la migración a KronIAM."""

from datetime import date
import json

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from models.unified_schema import (
    CatalogCourseRecord,
    CatalogEnrollmentRecord,
    CertificateRecord,
    ChallengeRecord,
    CoachingUserContextRecord,
    ConsentRecord,
    CourseRecord,
    DSARRequestRecord,
    EvaluationRecord,
    LearnerProfileRecord,
    NotificationRecord,
    PointsTransactionRecord,
    UnifiedBase,
    UserBadgeRecord,
    UserIdentityRecord,
    UserPointsRecord,
    UserStreakRecord,
    UserStudyDayRecord,
)
from scripts.migrate_user_refs_to_kroniam import (
    UserMigrationEntry,
    load_mapping,
    migrate_user_refs,
)


def _seed_legacy_user(engine, legacy_ref: str, other_ref: str) -> None:
    with Session(engine) as s:
        profile = LearnerProfileRecord(user_ref=legacy_ref, target_topic="Python", status="diagnosed")
        other_profile = LearnerProfileRecord(user_ref=other_ref, target_topic="SQL", status="diagnosed")
        s.add_all([profile, other_profile])
        s.flush()

        course = CourseRecord(
            user_ref=legacy_ref,
            profile_id=profile.id,
            topic="Python",
            title="Python 101",
            description="Intro",
        )
        cat = CatalogCourseRecord(owner_ref=legacy_ref, topic="Python", title="Cat 1", status="published")
        s.add_all([course, cat])
        s.flush()

        s.add_all(
            [
                CatalogEnrollmentRecord(catalog_course_id=cat.id, version=1, user_ref=legacy_ref, course_id=course.id),
                EvaluationRecord(
                    user_ref=legacy_ref,
                    course_id=course.id,
                    level_id="lvl-1",
                    overall_score=85.0,
                    objective_met=True,
                ),
                CoachingUserContextRecord(user_ref=legacy_ref, display_name="Ana"),
                ChallengeRecord(challenger_ref=legacy_ref, challenged_ref=other_ref, topic="Python", status="sent"),
                UserPointsRecord(user_ref=legacy_ref, total_points=500),
                UserPointsRecord(user_ref=other_ref, total_points=100),
                PointsTransactionRecord(
                    user_ref=legacy_ref,
                    delta_requested=500,
                    delta_applied=500,
                    balance_after=500,
                    source="level_passed",
                    issuer_service="levels",
                    actor_ref=legacy_ref,
                    idempotency_key="k1",
                ),
                UserStreakRecord(user_ref=legacy_ref, current_streak=3, longest_streak=5),
                UserStudyDayRecord(user_ref=legacy_ref, study_date=date(2026, 12, 1), first_source="level_passed"),
                UserBadgeRecord(user_ref=legacy_ref, badge_code="BADGE-1"),
                NotificationRecord(user_ref=legacy_ref, type="badge_awarded", payload={"message": "Hola"}),
                CertificateRecord(
                    user_ref=legacy_ref,
                    student_name="Ana",
                    course_name="Python 101",
                    certificate_code="CERT-MIG-1",
                ),
                ConsentRecord(user_ref=legacy_ref, purpose="educational_profiling", policy_version="2026.12.1"),
                DSARRequestRecord(user_ref=legacy_ref, request_type="export", status="completed"),
            ]
        )
        s.commit()


def test_migrate_user_refs_preserves_all_data_and_is_idempotent():
    engine = create_engine("sqlite:///:memory:")
    UnifiedBase.metadata.create_all(engine)
    _seed_legacy_user(engine, legacy_ref="42", other_ref="99")

    new_sub = "550e8400-e29b-41d4-a716-446655440000"
    entry = UserMigrationEntry(
        legacy_user_ref="42",
        kroniam_sub=new_sub,
        issuer="http://localhost:8080",
        organization_id="org-main",
    )

    # 1. Dry-run reporta los cambios pero no modifica la base.
    with engine.begin() as conn:
        preview = migrate_user_refs(conn, [entry], dry_run=True)
        assert preview["dry_run"] is True
        assert preview["total_rows_updated"] >= 15
        assert conn.execute(text("SELECT COUNT(*) FROM user_points WHERE user_ref = '42'")).scalar_one() == 1
        assert conn.execute(text("SELECT COUNT(*) FROM user_identities")).scalar_one() == 0

    # 2. Migración real: todas las tablas pasan al UUID de KronIAM y los datos de terceros siguen intactos.
    with engine.begin() as conn:
        summary = migrate_user_refs(conn, [entry], dry_run=False)
        assert summary["migrated_users"] == 1
        assert summary["skipped_users"] == 0
        assert summary["total_rows_updated"] >= 15

    with Session(engine) as s:
        assert s.query(LearnerProfileRecord).filter_by(user_ref=new_sub).count() == 1
        assert s.query(LearnerProfileRecord).filter_by(user_ref="42").count() == 0
        assert s.query(LearnerProfileRecord).filter_by(user_ref="99").count() == 1
        assert s.query(CourseRecord).filter_by(user_ref=new_sub).one().title == "Python 101"
        assert s.query(CatalogCourseRecord).filter_by(owner_ref=new_sub).count() == 1
        assert s.query(UserPointsRecord).filter_by(user_ref=new_sub).one().total_points == 500
        assert s.query(UserPointsRecord).filter_by(user_ref="99").one().total_points == 100
        assert s.query(UserStreakRecord).filter_by(user_ref=new_sub).one().current_streak == 3
        assert s.query(UserStudyDayRecord).filter_by(user_ref=new_sub).count() == 1
        assert s.query(UserBadgeRecord).filter_by(user_ref=new_sub).count() == 1
        assert s.query(NotificationRecord).filter_by(user_ref=new_sub).count() == 1
        assert s.query(CertificateRecord).filter_by(user_ref=new_sub).one().certificate_code == "CERT-MIG-1"
        assert s.query(ChallengeRecord).filter_by(challenger_ref=new_sub, challenged_ref="99").count() == 1
        assert s.query(ConsentRecord).filter_by(user_ref=new_sub).count() == 1
        assert s.query(DSARRequestRecord).filter_by(user_ref=new_sub).count() == 1

        identity = s.query(UserIdentityRecord).one()
        assert identity.issuer == "http://localhost:8080"
        assert identity.subject == new_sub
        assert identity.user_ref == new_sub
        assert identity.legacy_user_ref == "42"
        assert identity.organization_id == "org-main"

    # 3. Segunda ejecución es idempotente.
    with engine.begin() as conn:
        second = migrate_user_refs(conn, [entry], dry_run=False)
        assert second["migrated_users"] == 0
        assert second["skipped_users"] == 1
        assert second["total_rows_updated"] == 0


def test_migrate_user_refs_aborts_on_collision():
    engine = create_engine("sqlite:///:memory:")
    UnifiedBase.metadata.create_all(engine)
    new_sub = "550e8400-e29b-41d4-a716-446655440001"
    with Session(engine) as s:
        s.add_all(
            [
                UserPointsRecord(user_ref="42", total_points=200),
                UserPointsRecord(user_ref=new_sub, total_points=300),
            ]
        )
        s.commit()

    entry = UserMigrationEntry(legacy_user_ref="42", kroniam_sub=new_sub, issuer="http://localhost:8080")
    with pytest.raises(RuntimeError, match="Colisión detectada"):
        with engine.begin() as conn:
            migrate_user_refs(conn, [entry], dry_run=False)

    # La transacción hizo rollback: ninguna fila cambió.
    with Session(engine) as s:
        assert s.get(UserPointsRecord, "42").total_points == 200
        assert s.get(UserPointsRecord, new_sub).total_points == 300


def test_load_mapping_rejects_duplicates_and_missing_fields(tmp_path):
    valid = tmp_path / "ok.json"
    valid.write_text(
        json.dumps([{"legacy_user_ref": "1", "kroniam_sub": "uuid-1", "issuer": "http://localhost:8080/"}]),
        encoding="utf-8",
    )
    entries = load_mapping(valid)
    assert entries == [UserMigrationEntry("1", "uuid-1", "http://localhost:8080", None)]

    dup = tmp_path / "dup.json"
    dup.write_text(
        json.dumps(
            [
                {"legacy_user_ref": "1", "kroniam_sub": "uuid-1", "issuer": "http://localhost:8080"},
                {"legacy_user_ref": "1", "kroniam_sub": "uuid-2", "issuer": "http://localhost:8080"},
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicado"):
        load_mapping(dup)
