"""Tests de validación para Alembic y el esquema unificado multi-temática."""

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from models.unified_schema import (
    CourseActivityRecord,
    CourseLevelRecord,
    CourseModuleRecord,
    CourseRecord,
    LearnerProfileRecord,
    RubricCriterionRecord,
    RubricRecord,
    UnifiedBase,
)


def test_alembic_script_directory_loads():
    db_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(db_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(db_root / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    revs = list(script.walk_revisions())
    assert len(revs) == 1
    assert revs[0].revision == "0001_initial_unified"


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
    }
    assert expected.issubset(tables)

    with Session(engine) as session:
        profile = LearnerProfileRecord(
            user_ref="user-1",
            target_topic="Finanzas Personales",
            profile_payload={"goals": ["Presupuesto mensual"]},
        )
        rubric = RubricRecord(title="Rúbrica Presupuesto", passing_threshold=75.0)
        rubric.criteria.append(
            RubricCriterionRecord(
                name="Claridad",
                description="Categoriza ingresos y gastos",
                weight=1.0,
                levels_spec=[{"label": "Logrado", "score": 90}],
            )
        )
        course = CourseRecord(
            user_ref="user-1",
            profile=profile,
            topic="Finanzas Personales",
            title="Finanzas desde Cero",
            description="Curso adaptativo",
            learning_outcomes=["Crear presupuesto"],
        )
        module = CourseModuleRecord(order_index=1, title="Módulo 1", description="Bases")
        level = CourseLevelRecord(order_index=1, title="Nivel 1", rubric_id=rubric.id)
        level.activities.append(
            CourseActivityRecord(
                title="Ejercicio de flujo de caja",
                kind="practice",
                instructions="Lista tus gastos fijos",
            )
        )
        module.levels.append(level)
        course.modules.append(module)

        session.add_all([profile, rubric, course])
        session.commit()

        saved = session.query(CourseRecord).filter_by(user_ref="user-1").one()
        assert saved.topic == "Finanzas Personales"
        assert len(saved.modules[0].levels[0].activities) == 1
