BEGIN;

-- Running downgrade 0002_universal_ai_config -> 0001_initial_unified

ALTER TABLE courses DROP CONSTRAINT fk_courses_parent_course_id;

ALTER TABLE courses DROP COLUMN generation_metadata;

ALTER TABLE courses DROP COLUMN parent_course_id;

DROP INDEX idx_ai_provider_cap_prio;

DROP TABLE ai_provider_configs;

UPDATE alembic_version SET version_num='0001_initial_unified' WHERE alembic_version.version_num = '0002_universal_ai_config';

-- Running downgrade 0001_initial_unified -> 

DROP TABLE outbox_events;

DROP TABLE ai_traces;

DROP TABLE evaluations;

DROP TABLE user_activity_progress;

DROP TABLE user_course_progress;

DROP TABLE glossary_terms;

DROP TABLE course_activities;

DROP TABLE course_levels;

DROP TABLE rubric_criteria;

DROP TABLE rubrics;

DROP TABLE course_modules;

DROP TABLE courses;

DROP TABLE learner_profiles;

DELETE FROM alembic_version WHERE alembic_version.version_num = '0001_initial_unified';

DROP TABLE alembic_version;

COMMIT;

