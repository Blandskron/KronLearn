"""Tests de validación para Alembic (install + rollback), SQL export y esquema unificado."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from models.unified_schema import (
    AIProviderConfigRecord,
    CourseActivityRecord,
    CourseLevelRecord,
    CourseModuleRecord,
    CourseRecord,
    LearnerProfileRecord,
    RubricCriterionRecord,
    RubricRecord,
    UnifiedBase,
)


def test_alembic_install_and_rollback_lifecycle(tmp_path, monkeypatch):
    db_file = tmp_path / "test_alembic.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")

    db_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(db_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(db_root / "alembic"))

    script = ScriptDirectory.from_config(cfg)
    revs = list(script.walk_revisions())
    assert len(revs) == 11
    assert revs[0].revision == "0011_eval_appeals_peer_reviews"

    # Install (upgrade head)
    command.upgrade(cfg, "head")
    engine = create_engine(f"sqlite:///{db_file}")
    tables_after_up = set(inspect(engine).get_table_names())
    assert "ai_provider_configs" in tables_after_up
    assert "courses" in tables_after_up
    assert "certificates" in tables_after_up
    assert "certificate_credentials" in tables_after_up
    assert "certificate_audit_events" in tables_after_up
    assert "consent_records" in tables_after_up
    assert "dsar_requests" in tables_after_up
    assert "user_flashcard_progress" in tables_after_up
    assert "privacy_audit_logs" in tables_after_up
    assert "coaching_user_context" in tables_after_up
    assert "course_blueprints" in tables_after_up
    assert "challenges" in tables_after_up
    assert "challenge_duel_scores" in tables_after_up
    assert "notifications" in tables_after_up
    assert "user_points" in tables_after_up

    # Verificar tablas 0011, rollback -1 y regreso a head, luego rollback total a base
    assert "evaluation_appeals" in tables_after_up
    assert "peer_reviews" in tables_after_up
    review_indexes_up = {idx["name"] for idx in inspect(engine).get_indexes("curriculum_reviews")}
    assert "ix_curriculum_reviews_user_ref" in review_indexes_up

    command.downgrade(cfg, "-1")
    tables_after_down1 = set(inspect(engine).get_table_names())
    assert "evaluation_appeals" not in tables_after_down1
    assert "peer_reviews" not in tables_after_down1
    assert "challenge_duel_scores" in tables_after_down1
    assert "certificate_credentials" in tables_after_down1
    assert "certificate_audit_events" in tables_after_down1

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    tables_after_base = set(inspect(engine).get_table_names())
    assert "courses" not in tables_after_base


def test_unified_schema_create_and_roundtrip():
    engine = create_engine("sqlite:///:memory:")
    UnifiedBase.metadata.create_all(engine)

    tables = set(inspect(engine).get_table_names())
    expected = {
        "learner_profiles",
        "courses",
        "course_modules",
        "course_levels",
        "course_activities",
        "rubrics",
        "rubric_criteria",
        "glossary_terms",
        "user_course_progress",
        "user_activity_progress",
        "evaluations",
        "ai_traces",
        "outbox_events",
        "ai_provider_configs",
        "diagnostic_scenarios",
        "course_blueprints",
        "curriculum_reviews",
        "quick_training",
        "level_questions",
        "user_level_progress",
        "user_course_completions",
        "debate_prompts",
        "debate_answers",
        "coaching_user_context",
        "coaching_conversation_turns",
        "coaching_interactions",
        "challenges",
        "challenge_duel_scores",
        "user_points",
        "notifications",
        "certificates",
        "consent_records",
        "dsar_requests",
        "privacy_audit_logs",
    }
    assert expected.issubset(tables)

    with Session(engine) as session:
        provider_cfg = AIProviderConfigRecord(
            capability="curriculum_design",
            provider_type="ollama",
            base_url="http://localhost:11434/v1",
            model_name="qwen2.5:7b",
            priority=1,
            rate_limit_rpm=60,
        )
        profile = LearnerProfileRecord(
            user_ref="user-1",
            target_topic="Inteligencia Artificial",
            profile_payload={"goals": ["Redes neuronales"]},
        )
        rubric = RubricRecord(title="Rúbrica IA", passing_threshold=75.0)
        rubric.criteria.append(
            RubricCriterionRecord(
                name="Claridad",
                description="Explica backpropagation",
                weight=1.0,
                levels_spec=[{"label": "Logrado", "score": 90}],
            )
        )
        course = CourseRecord(
            user_ref="user-1",
            profile=profile,
            topic="Inteligencia Artificial",
            title="IA desde Cero",
            description="Curso adaptativo",
            learning_outcomes=["Comprender perceptrones"],
            generation_metadata={"provider": "ollama", "model": "qwen2.5:7b"},
        )
        module = CourseModuleRecord(order_index=1, title="Módulo 1", description="Bases")
        level = CourseLevelRecord(order_index=1, title="Nivel 1", rubric_id=rubric.id)
        level.activities.append(
            CourseActivityRecord(
                title="Ejercicio de gradiente",
                kind="practice",
                instructions="Calcula derivada parcial",
            )
        )
        module.levels.append(level)
        course.modules.append(module)

        session.add_all([provider_cfg, profile, rubric, course])
        session.commit()

        saved = session.query(CourseRecord).filter_by(user_ref="user-1").one()
        assert saved.topic == "Inteligencia Artificial"
        assert saved.generation_metadata["provider"] == "ollama"
        assert len(saved.modules[0].levels[0].activities) == 1


def test_retention_manager_purges_expired_records():
    from datetime import datetime, timedelta, timezone

    from models.unified_schema import (
        AITraceRecord,
        CoachingConversationTurnRecord,
        CoachingUserContextRecord,
        OutboxEventRecord,
    )
    from scripts.retention_manager import purge_expired_records

    engine = create_engine("sqlite:///:memory:")
    UnifiedBase.metadata.create_all(engine)
    now = datetime.now(timezone.utc)
    old_200d = now - timedelta(days=200)
    fresh_5d = now - timedelta(days=5)

    with Session(engine) as session:
        ctx = CoachingUserContextRecord(user_ref="u-ret-1")
        session.add(ctx)
        session.flush()
        session.add_all(
            [
                CoachingConversationTurnRecord(context_id=ctx.id, role="user", content="Antiguo", created_at=old_200d),
                CoachingConversationTurnRecord(context_id=ctx.id, role="user", content="Reciente", created_at=fresh_5d),
                AITraceRecord(
                    trace_id="t-old",
                    agent_name="coach",
                    user_ref="anon:123",
                    model_name="qwen2.5:7b",
                    prompt_version="1",
                    created_at=old_200d,
                ),
                OutboxEventRecord(
                    event_type="x",
                    aggregate_id="1",
                    status="processed",
                    created_at=old_200d,
                ),
            ]
        )
        session.commit()

        summary = purge_expired_records(session, coaching_days=90, traces_days=180, outbox_days=30, now=now)
        assert summary["coaching_turns_deleted"] == 1
        assert summary["ai_traces_deleted"] == 1
        assert summary["outbox_events_deleted"] == 1
        assert session.query(CoachingConversationTurnRecord).count() == 1
