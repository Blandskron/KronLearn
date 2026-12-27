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
    assert len(revs) == 21
    assert revs[0].revision == "0021_kroniam_user_identities"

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

    # Verificar tablas 0011 y 0012
    assert "evaluation_appeals" in tables_after_up
    assert "peer_reviews" in tables_after_up
    assert "points_transactions" in tables_after_up
    review_indexes_up = {idx["name"] for idx in inspect(engine).get_indexes("curriculum_reviews")}
    assert "ix_curriculum_reviews_user_ref" in review_indexes_up
    points_indexes_up = {idx["name"] for idx in inspect(engine).get_indexes("user_points")}
    assert "ix_user_points_ranking" in points_indexes_up
    assert {"user_streaks", "user_study_days", "user_badges", "points_award_rejections"} <= tables_after_up
    assert "hidden_from_leaderboard" in {c["name"] for c in inspect(engine).get_columns("user_points")}

    assert "status" in {c["name"] for c in inspect(engine).get_columns("learner_profiles")}
    assert not ({"ai_traces", "user_course_progress"} & tables_after_up)

    assert "level_attempts" in tables_after_up and not ({"rubrics", "rubric_criteria"} & tables_after_up)
    assert "sync_status" in {c["name"] for c in inspect(engine).get_columns("courses")}

    catalog_tables = {"catalog_courses", "catalog_course_versions", "catalog_enrollments", "certificate_reviews"}
    assert catalog_tables <= tables_after_up
    review_indexes = {idx["name"] for idx in inspect(engine).get_indexes("certificate_reviews")}
    assert "ix_certificate_reviews_catalog_status" in review_indexes

    notif_columns = {c["name"]: c for c in inspect(engine).get_columns("notifications")}
    assert {"issuer", "idempotency_key", "read_at"} <= notif_columns.keys()
    assert notif_columns["user_ref"]["type"].length == 128
    notif_indexes = {idx["name"]: idx for idx in inspect(engine).get_indexes("notifications")}
    assert notif_indexes["uq_notifications_issuer_user_idempotency"]["unique"]
    assert "ix_notifications_user_read_created" in notif_indexes
    assert "ix_notifications_user_ref" not in notif_indexes
    assert "user_identities" in tables_after_up
    id_uniques = {uc["name"] for uc in inspect(engine).get_unique_constraints("user_identities")}
    assert {"uq_user_identities_issuer_subject", "uq_user_identities_user_ref"} <= id_uniques

    # Rollback de 0021: elimina user_identities sin tocar el resto del esquema
    command.downgrade(cfg, "-1")
    assert "user_identities" not in set(inspect(engine).get_table_names())
    assert "notifications" in set(inspect(engine).get_table_names())

    # Rollback de 0020: quita emisor, idempotencia y lectura; recupera el índice anterior
    command.downgrade(cfg, "-1")
    notif_columns_down = {c["name"]: c for c in inspect(engine).get_columns("notifications")}
    assert not ({"issuer", "idempotency_key", "read_at"} & notif_columns_down.keys())
    assert notif_columns_down["user_ref"]["type"].length == 255
    assert "ix_notifications_user_ref" in {idx["name"] for idx in inspect(engine).get_indexes("notifications")}

    # Rollback de 0019: retira el catálogo sin tocar los cursos
    command.downgrade(cfg, "-1")
    tables_after_0019_down = set(inspect(engine).get_table_names())
    assert not (catalog_tables & tables_after_0019_down) and "courses" in tables_after_0019_down

    # Rollback de 0018: recrea las rúbricas vacías y quita intentos y estado de sincronización
    command.downgrade(cfg, "-1")
    tables_after_0018_down = set(inspect(engine).get_table_names())
    assert {"rubrics", "rubric_criteria"} <= tables_after_0018_down and "level_attempts" not in tables_after_0018_down
    assert "sync_status" not in {c["name"] for c in inspect(engine).get_columns("courses")}

    # Rollback de 0017: migración de datos sin cambios de esquema
    command.downgrade(cfg, "-1")
    assert "level_questions" in set(inspect(engine).get_table_names())

    # Rollback de 0016: recrea las tablas retiradas, vacías
    command.downgrade(cfg, "-1")
    assert {"ai_traces", "user_course_progress"} <= set(inspect(engine).get_table_names())

    # Rollback de 0015: quita el estado del perfil
    command.downgrade(cfg, "-1")
    assert "status" not in {c["name"] for c in inspect(engine).get_columns("learner_profiles")}

    # Rollback de 0014: quita la preferencia y los rechazos, conserva saldos
    command.downgrade(cfg, "-1")
    assert "points_award_rejections" not in set(inspect(engine).get_table_names())
    assert "hidden_from_leaderboard" not in {c["name"] for c in inspect(engine).get_columns("user_points")}

    # Rollback de 0013: elimina rachas e insignias y conserva puntos y ledger
    command.downgrade(cfg, "-1")
    tables_after_progress_down = set(inspect(engine).get_table_names())
    assert not ({"user_streaks", "user_study_days", "user_badges"} & tables_after_progress_down)
    assert {"user_points", "points_transactions"} <= tables_after_progress_down

    # Rollback de 0012: elimina el ledger y conserva los saldos
    command.downgrade(cfg, "-1")
    tables_after_ledger_down = set(inspect(engine).get_table_names())
    assert "points_transactions" not in tables_after_ledger_down
    assert "user_points" in tables_after_ledger_down
    assert "ix_user_points_ranking" not in {idx["name"] for idx in inspect(engine).get_indexes("user_points")}

    # Rollback de 0011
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
        "glossary_terms",
        "user_activity_progress",
        "evaluations",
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
        "points_transactions",
        "notifications",
        "certificates",
        "consent_records",
        "dsar_requests",
        "privacy_audit_logs",
    }
    assert expected.issubset(tables)
    assert not ({"ai_traces", "user_course_progress"} & tables)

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
        level = CourseLevelRecord(order_index=1, title="Nivel 1", rubric_id="rub-ia-1")
        level.activities.append(
            CourseActivityRecord(
                title="Ejercicio de gradiente",
                kind="practice",
                instructions="Calcula derivada parcial",
            )
        )
        module.levels.append(level)
        course.modules.append(module)

        session.add_all([provider_cfg, profile, course])
        session.commit()

        saved = session.query(CourseRecord).filter_by(user_ref="user-1").one()
        assert saved.topic == "Inteligencia Artificial"
        assert saved.generation_metadata["provider"] == "ollama"
        assert len(saved.modules[0].levels[0].activities) == 1


def test_retention_manager_purges_expired_records():
    from datetime import datetime, timedelta, timezone

    from models.unified_schema import (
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
                OutboxEventRecord(
                    event_type="x",
                    aggregate_id="1",
                    status="processed",
                    created_at=old_200d,
                ),
            ]
        )
        session.commit()

        summary = purge_expired_records(session, coaching_days=90, outbox_days=30, now=now)
        assert summary["coaching_turns_deleted"] == 1
        assert "ai_traces_deleted" not in summary
        assert summary["outbox_events_deleted"] == 1
        assert session.query(CoachingConversationTurnRecord).count() == 1


def test_points_ledger_backfill_matches_existing_balances(tmp_path, monkeypatch):
    """0012 crea un movimiento de apertura por saldo existente: la suma del ledger iguala el saldo."""
    from datetime import datetime, timezone

    from sqlalchemy import text

    db_file = tmp_path / "test_ledger_backfill.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    db_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(db_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(db_root / "alembic"))

    command.upgrade(cfg, "0011_eval_appeals_peer_reviews")
    engine = create_engine(f"sqlite:///{db_file}")
    now = datetime.now(timezone.utc)
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO user_points (user_ref, total_points, last_updated) VALUES (:u, :p, :t)"),
            [{"u": "ana", "p": 120, "t": now}, {"u": "beto", "p": 0, "t": now}, {"u": "carla", "p": 45, "t": now}],
        )

    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT user_ref, delta_applied, balance_after, source, issuer_service, idempotency_key "
                "FROM points_transactions ORDER BY user_ref"
            )
        ).all()
        mismatches = conn.execute(
            text(
                "SELECT COUNT(*) FROM user_points up LEFT JOIN ("
                "  SELECT user_ref, SUM(delta_applied) AS s FROM points_transactions GROUP BY user_ref"
                ") l ON l.user_ref = up.user_ref WHERE COALESCE(l.s, 0) <> up.total_points"
            )
        ).scalar_one()

    assert [(r.user_ref, r.delta_applied, r.balance_after) for r in rows] == [("ana", 120, 120), ("carla", 45, 45)]
    assert {(r.source, r.issuer_service, r.idempotency_key) for r in rows} == {
        ("migration", "migration", "opening-balance")
    }
    assert mismatches == 0


def test_tier_badges_backfill_matches_existing_balances(tmp_path, monkeypatch):
    """0013 otorga las insignias de rango que ya corresponden a cada saldo (5000 puntos por rango)."""
    from datetime import datetime, timezone

    from sqlalchemy import text

    db_file = tmp_path / "test_badges_backfill.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    db_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(db_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(db_root / "alembic"))

    command.upgrade(cfg, "0012_points_ledger")
    engine = create_engine(f"sqlite:///{db_file}")
    now = datetime.now(timezone.utc)
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO user_points (user_ref, total_points, last_updated) VALUES (:u, :p, :t)"),
            [
                {"u": "ana", "p": 4999, "t": now},
                {"u": "beto", "p": 5000, "t": now},
                {"u": "carla", "p": 12000, "t": now},
                {"u": "dani", "p": 25000, "t": now},
            ],
        )

    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT user_ref, badge_code FROM user_badges ORDER BY user_ref, badge_code")).all()

    assert [(r.user_ref, r.badge_code) for r in rows] == [
        ("beto", "BADGE-TIER-2-PRACTICANTE"),
        ("carla", "BADGE-TIER-2-PRACTICANTE"),
        ("carla", "BADGE-TIER-3-ESPECIALISTA"),
        ("dani", "BADGE-TIER-2-PRACTICANTE"),
        ("dani", "BADGE-TIER-3-ESPECIALISTA"),
        ("dani", "BADGE-TIER-4-ESTRATEGA"),
        ("dani", "BADGE-TIER-5-MAESTRO"),
    ]


def test_retention_consolidates_points_ledger_without_breaking_balances():
    """Los movimientos de XP vencidos se consolidan en uno por usuario: saldo y cadena intactos."""
    from datetime import datetime, timedelta, timezone

    from models.unified_schema import (
        PointsAwardRejectionRecord,
        PointsTransactionRecord,
        UserBadgeRecord,
        UserPointsRecord,
        UserStudyDayRecord,
    )
    from scripts.retention_manager import purge_expired_records

    engine = create_engine("sqlite:///:memory:")
    UnifiedBase.metadata.create_all(engine)
    now = datetime(2026, 12, 4, tzinfo=timezone.utc)
    old = now - timedelta(days=500)

    def tx(id_, delta, after, when, key):
        return PointsTransactionRecord(
            id=id_, user_ref="ana", delta_requested=delta, delta_applied=delta, balance_after=after,
            source="level_passed", issuer_service="levels", idempotency_key=key, created_at=when,
        )

    with Session(engine) as session:
        session.add(UserPointsRecord(user_ref="ana", total_points=5080))
        session.add_all([
            tx("t1", 3000, 3000, old, "k1"),
            tx("t2", 2000, 5000, old + timedelta(days=1), "k2"),
            tx("t3", 80, 5080, now - timedelta(days=10), "k3"),
        ])
        session.add(UserBadgeRecord(user_ref="ana", badge_code="BADGE-TIER-2-PRACTICANTE", source_transaction_id="t2"))
        session.add_all([
            UserStudyDayRecord(user_ref="ana", study_date=(now - timedelta(days=400)).date(), first_source="level_passed"),
            UserStudyDayRecord(user_ref="ana", study_date=(now - timedelta(days=3)).date(), first_source="level_passed"),
            PointsAwardRejectionRecord(user_ref="ana", issuer_service="levels", source="level_passed", points=50,
                                       reason="daily_cap", created_at=now - timedelta(days=100)),
        ])
        session.commit()

        preview = purge_expired_records(session, now=now, dry_run=True)
        assert preview["points_transactions_consolidated"] == 2
        assert session.query(PointsTransactionRecord).count() == 3  # el ensayo no modifica nada

        summary = purge_expired_records(session, now=now)
        assert summary["points_ledger_users_consolidated"] == 1
        assert summary["study_days_deleted"] == 1
        assert summary["award_rejections_deleted"] == 1

        rows = session.query(PointsTransactionRecord).order_by(PointsTransactionRecord.created_at).all()
        assert [(r.source, r.delta_applied, r.balance_after) for r in rows] == [
            ("consolidated", 5000, 5000),
            ("level_passed", 80, 5080),
        ]
        assert sum(r.delta_applied for r in rows) == session.get(UserPointsRecord, "ana").total_points
        assert session.query(UserBadgeRecord).one().source_transaction_id is None

        # Idempotente: una segunda corrida no vuelve a consolidar el mismo movimiento.
        again = purge_expired_records(session, now=now)
        assert again["points_ledger_users_consolidated"] == 0


def test_offline_sql_export_covers_every_migration(monkeypatch):
    """`db_manager.py export-sql` genera SQL sin conexión hasta head y de vuelta (antes fallaba en 0011)."""
    import io

    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@offline-host:5432/kronlearn_db")
    db_root = Path(__file__).resolve().parents[1]

    def run(action, revision):
        cfg = Config(str(db_root / "alembic.ini"))
        cfg.set_main_option("script_location", str(db_root / "alembic"))
        cfg.output_buffer = io.StringIO()
        getattr(command, action)(cfg, revision, sql=True)
        return cfg.output_buffer.getvalue()

    up = run("upgrade", "head")
    assert "ALTER TABLE evaluations DROP CONSTRAINT IF EXISTS evaluations_course_id_fkey" in up
    assert "CREATE INDEX IF NOT EXISTS ix_evaluations_course_id" in up
    assert "CREATE TABLE points_award_rejections" in up
    assert up.count("CREATE TABLE ") == 51  # 50 tablas creadas en la historia + alembic_version
    assert "CREATE TABLE user_identities" in up
    assert "CREATE TABLE catalog_course_versions" in up and "CREATE TABLE certificate_reviews" in up
    assert "CREATE TABLE level_attempts" in up and "DROP TABLE rubric_criteria" in up
    assert "UPDATE learner_profiles SET status = 'diagnosed'" in up

    down = run("downgrade", "head:base")
    assert "DROP TABLE points_award_rejections" in down
    assert "DROP TABLE learner_profiles" in down


def test_0017_reshuffles_question_keys_and_marks_course_source(tmp_path, monkeypatch):
    """0017 conserva la opción correcta de cada pregunta (cambia su letra) y marca el origen de los cursos."""
    db_file = tmp_path / "integrity.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    db_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(db_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(db_root / "alembic"))
    command.upgrade(cfg, "0016_drop_orphan_tables")

    engine = create_engine(f"sqlite:///{db_file}")
    now = "2026-12-05 00:00:00"
    with engine.begin() as conn:
        for course_id, rubric in (("c-bp", "rub-1"), ("c-own", None)):
            conn.exec_driver_sql(
                "INSERT INTO courses (id, user_ref, topic, title, description, learning_outcomes, is_catalog_seed,"
                " status, generation_metadata, created_at) VALUES (?, 'u-1', 'SQL', 'Curso', '', '[]', 0, 'active', '{}', ?)",
                (course_id, now),
            )
            conn.exec_driver_sql(
                "INSERT INTO course_levels (id, course_id, order_index, title, learning_objectives, passing_threshold,"
                " rubric_id) VALUES (?, ?, 1, 'Nivel', '[]', 70.0, ?)",
                (f"l-{course_id}", course_id, rubric),
            )
        for i in range(40):
            conn.exec_driver_sql(
                "INSERT INTO level_questions (id, level_id, prompt, options, correct_option, explanation)"
                " VALUES (?, 'l-c-bp', 'P', ?, 'A', '')",
                (f"q-{i}", '{"A": "correcta", "B": "b", "C": "c", "D": "d"}'),
            )

    command.upgrade(cfg, "0017_level_question_integrity")

    import json

    with engine.connect() as conn:
        rows = conn.exec_driver_sql("SELECT options, correct_option FROM level_questions").all()
        assert all(json.loads(options)[correct] == "correcta" for options, correct in rows)
        assert len({correct for _, correct in rows}) > 1  # la clave deja de ser siempre "A"
        sources = dict(conn.exec_driver_sql("SELECT id, generation_metadata FROM courses").all())
        assert json.loads(sources["c-bp"])["source"] == "blueprint"
        assert json.loads(sources["c-own"])["source"] == "authoring"


def test_0018_renumbers_duplicates_and_closes_progress_status(tmp_path, monkeypatch):
    """0018 renumera órdenes repetidos antes de la unicidad y deja el estado de progreso en in_progress/passed."""
    import pytest
    from sqlalchemy.exc import IntegrityError

    db_file = tmp_path / "consistency.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    db_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(db_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(db_root / "alembic"))
    command.upgrade(cfg, "0017_level_question_integrity")

    engine = create_engine(f"sqlite:///{db_file}")
    now = "2026-12-05 00:00:00"
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO courses (id, user_ref, topic, title, description, learning_outcomes, is_catalog_seed, status,"
            " generation_metadata, created_at) VALUES ('c1', 'u-1', 'SQL', 'Curso', '', '[]', 0, 'active', '{}', ?)",
            (now,),
        )
        for level_id, order in (("l-a", 1), ("l-b", 2), ("l-c", 2), ("l-d", 3)):
            conn.exec_driver_sql(
                "INSERT INTO course_levels (id, course_id, order_index, title, learning_objectives, passing_threshold)"
                " VALUES (?, 'c1', ?, 'Nivel', '[]', 70.0)",
                (level_id, order),
            )
        for level_id, status, passed in (("l-a", "completed", 1), ("l-b", "in_progress", 0)):
            conn.exec_driver_sql(
                "INSERT INTO user_level_progress (id, user_ref, course_id, level_id, status, score, passed, feedback,"
                " updated_at) VALUES (?, 'u-1', 'c1', ?, ?, 90.0, ?, '', ?)",
                (f"p-{level_id}", level_id, status, passed, now),
            )

    command.upgrade(cfg, "0018_learning_paths_consistency")

    with engine.connect() as conn:
        orders = dict(conn.exec_driver_sql("SELECT id, order_index FROM course_levels ORDER BY id").all())
        assert orders == {"l-a": 1, "l-b": 2, "l-c": 3, "l-d": 4}
        statuses = dict(conn.exec_driver_sql("SELECT level_id, status FROM user_level_progress").all())
        assert statuses == {"l-a": "passed", "l-b": "in_progress"}
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.exec_driver_sql("UPDATE user_level_progress SET status = 'completed' WHERE level_id = 'l-a'")
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO course_levels (id, course_id, order_index, title, learning_objectives, passing_threshold)"
            " VALUES ('l-e', 'c1', 4, 'Duplicado', '[]', 70.0)"
        )


def test_0020_keeps_existing_notifications_and_enforces_idempotency(tmp_path, monkeypatch):
    """0020 conserva los avisos existentes y rechaza un segundo aviso con el mismo emisor, destinatario y clave."""
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    db_file = tmp_path / "notifications.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    db_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(db_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(db_root / "alembic"))
    command.upgrade(cfg, "0019_learning_paths_catalog")

    engine = create_engine(f"sqlite:///{db_file}")
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO notifications (user_ref, type, payload, is_read, created_at) "
                "VALUES ('u1', 'system', '{\"message\": \"hola\"}', 0, '2026-01-01 00:00:00+00:00')"
            )
        )
    command.upgrade(cfg, "head")

    insert = text(
        "INSERT INTO notifications (user_ref, type, payload, issuer, idempotency_key) "
        "VALUES (:u, 'badge_awarded', '{}', :issuer, :key)"
    )
    with engine.begin() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM notifications WHERE issuer IS NULL")).scalar() == 1
        conn.execute(insert, {"u": "u1", "issuer": "gamification", "key": "badge:B2"})
        conn.execute(insert, {"u": "u2", "issuer": "gamification", "key": "badge:B2"})  # otro destinatario
        conn.execute(insert, {"u": "u1", "issuer": "challenges", "key": "badge:B2"})  # otro emisor
        conn.execute(insert, {"u": "u1", "issuer": "gamification", "key": None})
        conn.execute(insert, {"u": "u1", "issuer": "gamification", "key": None})  # sin clave no se restringe
        # Valores por defecto en la base de datos
        row = conn.execute(text("SELECT is_read, created_at FROM notifications WHERE user_ref = 'u2'")).one()
        assert row.is_read in (0, False) and row.created_at is not None
    try:
        with engine.begin() as conn:
            conn.execute(insert, {"u": "u1", "issuer": "gamification", "key": "badge:B2"})
        raise AssertionError("se aceptó un aviso duplicado")
    except IntegrityError:
        pass


def test_retention_purges_old_notifications_and_scrub_is_manual():
    from datetime import datetime, timedelta, timezone

    from models.unified_schema import NotificationRecord
    from scripts.retention_manager import purge_expired_records, scrub_notification_third_party_refs

    engine = create_engine("sqlite:///:memory:")
    UnifiedBase.metadata.create_all(engine)
    now = datetime.now(timezone.utc)

    def notif(is_read, days, payload=None, notif_type="system"):
        return NotificationRecord(
            user_ref="u1",
            type=notif_type,
            payload=payload or {"message": "m"},
            is_read=is_read,
            created_at=now - timedelta(days=days),
        )

    with Session(engine) as session:
        session.add_all(
            [
                notif(True, 100),  # leído vencido
                notif(True, 10),
                notif(False, 200),  # no leído vencido
                notif(False, 100),
                notif(False, 5, {"message": "Texto del retador", "from_user": "u2", "challenge_id": "c1"}, "challenge_received"),
                notif(False, 5, {"message": "ok", "actor_ref": "u2", "status": "accepted"}, "challenge_status"),
            ]
        )
        session.commit()

        preview = purge_expired_records(session, now=now, dry_run=True)
        assert preview["notifications_read_deleted"] == 1 and preview["notifications_unread_deleted"] == 1
        assert session.query(NotificationRecord).count() == 6

        summary = purge_expired_records(session, now=now)
        assert summary["notifications_read_deleted"] == 1 and summary["notifications_unread_deleted"] == 1
        assert session.query(NotificationRecord).count() == 4

        # La purga nunca toca los payloads: la limpieza de user_ref de terceros es un paso aparte y manual.
        assert session.query(NotificationRecord).filter(NotificationRecord.type == "challenge_received").one().payload[
            "from_user"
        ] == "u2"
        assert scrub_notification_third_party_refs(session, dry_run=True) == {"notifications_scrubbed": 2}
        assert scrub_notification_third_party_refs(session) == {"notifications_scrubbed": 2}
        payloads = [n.payload for n in session.query(NotificationRecord).filter(NotificationRecord.type.like("challenge_%"))]
        assert sorted(payloads, key=lambda p: p.get("message", "")) == [
            {"challenge_id": "c1"},  # el texto del retador también se retira
            {"message": "ok", "status": "accepted"},
        ]
        assert scrub_notification_third_party_refs(session) == {"notifications_scrubbed": 0}
