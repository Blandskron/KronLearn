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
    assert len(revs) == 2
    assert revs[0].revision == "0002_universal_ai_config"

    # Install (upgrade head)
    command.upgrade(cfg, "head")
    engine = create_engine(f"sqlite:///{db_file}")
    tables_after_up = set(inspect(engine).get_table_names())
    assert "ai_provider_configs" in tables_after_up
    assert "courses" in tables_after_up

    # Rollback to 0001 and back to head, then full rollback to base
    command.downgrade(cfg, "-1")
    tables_after_down1 = set(inspect(engine).get_table_names())
    assert "ai_provider_configs" not in tables_after_down1
    assert "courses" in tables_after_down1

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
