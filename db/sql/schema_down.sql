BEGIN;

-- Running downgrade 0021_kroniam_user_identities -> 0020_notifications_reliability

DROP INDEX ix_user_identities_org;

DROP TABLE user_identities;

UPDATE alembic_version SET version_num='0020_notifications_reliability' WHERE alembic_version.version_num = '0021_kroniam_user_identities';

-- Running downgrade 0020_notifications_reliability -> 0019_learning_paths_catalog

DROP INDEX uq_notifications_issuer_user_idempotency;

DROP INDEX ix_notifications_user_read_created;

CREATE INDEX ix_notifications_user_ref ON notifications (user_ref);

ALTER TABLE notifications ALTER COLUMN created_at DROP DEFAULT;

ALTER TABLE notifications ALTER COLUMN is_read DROP DEFAULT;

ALTER TABLE notifications ALTER COLUMN user_ref TYPE VARCHAR(255);

ALTER TABLE notifications DROP COLUMN read_at;

ALTER TABLE notifications DROP COLUMN idempotency_key;

ALTER TABLE notifications DROP COLUMN issuer;

UPDATE alembic_version SET version_num='0019_learning_paths_catalog' WHERE alembic_version.version_num = '0020_notifications_reliability';

-- Running downgrade 0019_learning_paths_catalog -> 0018_learning_paths_consistency

DROP INDEX ix_certificate_reviews_catalog_status;

DROP INDEX ix_certificate_reviews_user_ref;

DROP TABLE certificate_reviews;

DROP INDEX ix_catalog_enrollments_user_ref;

DROP INDEX ix_catalog_enrollments_catalog_course_id;

DROP TABLE catalog_enrollments;

DROP TABLE catalog_course_versions;

DROP INDEX ix_catalog_courses_owner_ref;

DROP TABLE catalog_courses;

UPDATE alembic_version SET version_num='0018_learning_paths_consistency' WHERE alembic_version.version_num = '0019_learning_paths_catalog';

-- Running downgrade 0018_learning_paths_consistency -> 0017_level_question_integrity

CREATE TABLE rubrics (
    id VARCHAR(36) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    passing_threshold FLOAT NOT NULL, 
    evaluation_methodology VARCHAR(64) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE TABLE rubric_criteria (
    id VARCHAR(36) NOT NULL, 
    rubric_id VARCHAR(36) NOT NULL, 
    name VARCHAR(255) NOT NULL, 
    description TEXT NOT NULL, 
    weight FLOAT NOT NULL, 
    levels_spec JSON NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(rubric_id) REFERENCES rubrics (id) ON DELETE CASCADE
);

CREATE INDEX ix_rubric_criteria_rubric_id ON rubric_criteria (rubric_id);

ALTER TABLE courses DROP COLUMN sync_status;

DROP INDEX ix_level_attempts_user_level_created;

DROP TABLE level_attempts;

ALTER TABLE user_level_progress DROP CONSTRAINT ck_user_level_progress_status;

UPDATE user_level_progress SET status = 'completed' WHERE status = 'passed';

ALTER TABLE course_levels DROP CONSTRAINT uq_course_levels_course_order;

UPDATE alembic_version SET version_num='0017_level_question_integrity' WHERE alembic_version.version_num = '0018_learning_paths_consistency';

-- Running downgrade 0017_level_question_integrity -> 0016_drop_orphan_tables

UPDATE alembic_version SET version_num='0016_drop_orphan_tables' WHERE alembic_version.version_num = '0017_level_question_integrity';

-- Running downgrade 0016_drop_orphan_tables -> 0015_profile_status_outbox

CREATE TABLE user_course_progress (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(36) NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    mastery_score FLOAT, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_user_level_progress UNIQUE (user_ref, level_id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE, 
    FOREIGN KEY(level_id) REFERENCES course_levels (id) ON DELETE CASCADE
);

CREATE INDEX ix_user_course_progress_user_ref ON user_course_progress (user_ref);

CREATE TABLE ai_traces (
    id VARCHAR(36) NOT NULL, 
    trace_id VARCHAR(64) NOT NULL, 
    agent_name VARCHAR(64) NOT NULL, 
    user_ref VARCHAR(128), 
    model_name VARCHAR(64) NOT NULL, 
    prompt_version VARCHAR(32) NOT NULL, 
    latency_ms INTEGER NOT NULL, 
    total_tokens INTEGER NOT NULL, 
    schema_valid BOOLEAN NOT NULL, 
    error_detail TEXT, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_ai_traces_trace_id ON ai_traces (trace_id);

CREATE INDEX ix_ai_traces_agent_name ON ai_traces (agent_name);

UPDATE alembic_version SET version_num='0015_profile_status_outbox' WHERE alembic_version.version_num = '0016_drop_orphan_tables';

-- Running downgrade 0015_profile_status_outbox -> 0014_gamification_privacy_abuse

ALTER TABLE learner_profiles DROP COLUMN status;

UPDATE alembic_version SET version_num='0014_gamification_privacy_abuse' WHERE alembic_version.version_num = '0015_profile_status_outbox';

-- Running downgrade 0014_gamification_privacy_abuse -> 0013_gamification_progress

DROP INDEX ix_points_award_rejections_user;

DROP INDEX ix_points_award_rejections_issuer_created;

DROP TABLE points_award_rejections;

ALTER TABLE user_points DROP COLUMN hidden_from_leaderboard;

UPDATE alembic_version SET version_num='0013_gamification_progress' WHERE alembic_version.version_num = '0014_gamification_privacy_abuse';

-- Running downgrade 0013_gamification_progress -> 0012_points_ledger

DROP TABLE user_badges;

DROP TABLE user_study_days;

DROP TABLE user_streaks;

UPDATE alembic_version SET version_num='0012_points_ledger' WHERE alembic_version.version_num = '0013_gamification_progress';

-- Running downgrade 0012_points_ledger -> 0011_eval_appeals_peer_reviews

DROP INDEX ix_user_points_ranking;

DROP INDEX ix_points_transactions_user_created;

DROP TABLE points_transactions;

UPDATE alembic_version SET version_num='0011_eval_appeals_peer_reviews' WHERE alembic_version.version_num = '0012_points_ledger';

-- Running downgrade 0011_eval_appeals_peer_reviews -> 0010_curriculum_reviews_user_ref

DROP INDEX ix_peer_reviews_reviewer_ref;

DROP INDEX ix_peer_reviews_evaluation_id;

DROP TABLE peer_reviews;

DROP INDEX ix_evaluation_appeals_user_ref;

DROP INDEX ix_evaluation_appeals_evaluation_id;

DROP TABLE evaluation_appeals;

DROP INDEX ix_evaluations_course_id;

UPDATE alembic_version SET version_num='0010_curriculum_reviews_user_ref' WHERE alembic_version.version_num = '0011_eval_appeals_peer_reviews';

-- Running downgrade 0010_curriculum_reviews_user_ref -> 0009_challenge_duel_scores

DROP INDEX ix_curriculum_reviews_user_ref;

UPDATE alembic_version SET version_num='0009_challenge_duel_scores' WHERE alembic_version.version_num = '0010_curriculum_reviews_user_ref';

-- Running downgrade 0009_challenge_duel_scores -> 0008_cert_credentials_audit

DROP INDEX ix_challenge_duel_scores_submitted_at;

DROP INDEX ix_challenge_duel_scores_pseudonym_handle;

DROP INDEX ix_challenge_duel_scores_user_ref;

DROP INDEX ix_challenge_duel_scores_challenge_id;

DROP TABLE challenge_duel_scores;

DROP INDEX ix_challenges_status;

DROP INDEX ix_challenges_created_at;

UPDATE alembic_version SET version_num='0008_cert_credentials_audit' WHERE alembic_version.version_num = '0009_challenge_duel_scores';

-- Running downgrade 0008_cert_credentials_audit -> 0007_activities_flashcards

DROP INDEX idx_cert_audit_code_created;

DROP INDEX ix_certificate_audit_events_type;

DROP INDEX ix_certificate_audit_events_code;

DROP TABLE certificate_audit_events;

DROP INDEX ix_certificate_credentials_status;

DROP INDEX ix_certificate_credentials_course_id;

DROP INDEX ix_certificate_credentials_idempotency_key;

DROP INDEX ix_certificate_credentials_code;

DROP TABLE certificate_credentials;

UPDATE alembic_version SET version_num='0007_activities_flashcards' WHERE alembic_version.version_num = '0008_cert_credentials_audit';

-- Running downgrade 0007_activities_flashcards -> 0006_privacy_audit_logs

DROP INDEX ix_user_flashcard_progress_next_review;

DROP INDEX ix_user_flashcard_progress_user_ref;

DROP TABLE user_flashcard_progress;

ALTER TABLE glossary_terms DROP CONSTRAINT uq_glossary_topic_term;

DROP INDEX ix_course_activities_course_level;

UPDATE alembic_version SET version_num='0006_privacy_audit_logs' WHERE alembic_version.version_num = '0007_activities_flashcards';

-- Running downgrade 0006_privacy_audit_logs -> 0005_privacy_dsar_requests

DROP INDEX idx_privacy_audit_action;

DROP INDEX ix_privacy_audit_logs_actor_ref_hash;

DROP TABLE privacy_audit_logs;

UPDATE alembic_version SET version_num='0005_privacy_dsar_requests' WHERE alembic_version.version_num = '0006_privacy_audit_logs';

-- Running downgrade 0005_privacy_dsar_requests -> 0004_privacy_consent_records

DROP INDEX idx_dsar_user_type;

DROP INDEX ix_dsar_requests_user_ref;

DROP TABLE dsar_requests;

UPDATE alembic_version SET version_num='0004_privacy_consent_records' WHERE alembic_version.version_num = '0005_privacy_dsar_requests';

-- Running downgrade 0004_privacy_consent_records -> 0003_complete_backend_tables

DROP INDEX idx_consent_user_purpose;

DROP INDEX ix_consent_records_user_ref;

DROP TABLE consent_records;

UPDATE alembic_version SET version_num='0003_complete_backend_tables' WHERE alembic_version.version_num = '0004_privacy_consent_records';

-- Running downgrade 0003_complete_backend_tables -> 0002_universal_ai_config

DROP TABLE certificates;

DROP TABLE notifications;

DROP TABLE user_points;

DROP TABLE challenges;

DROP TABLE coaching_interactions;

DROP TABLE coaching_conversation_turns;

DROP TABLE coaching_user_context;

DROP TABLE debate_answers;

DROP TABLE debate_prompts;

DROP TABLE user_course_completions;

DROP TABLE user_level_progress;

DROP TABLE level_questions;

DROP TABLE quick_training;

DROP TABLE curriculum_reviews;

DROP TABLE course_blueprints;

DROP TABLE diagnostic_scenarios;

ALTER TABLE evaluations DROP COLUMN module_id;

DROP INDEX ix_course_activities_topic;

DROP INDEX ix_course_activities_course_id;

ALTER TABLE course_activities DROP COLUMN created_at;

ALTER TABLE course_activities DROP COLUMN topic;

ALTER TABLE course_activities DROP COLUMN course_id;

DROP INDEX ix_course_levels_course_id;

ALTER TABLE course_levels DROP COLUMN passing_threshold;

ALTER TABLE course_levels DROP COLUMN course_id;

ALTER TABLE course_levels ALTER COLUMN module_id SET NOT NULL;

ALTER TABLE learner_profiles DROP COLUMN country;

ALTER TABLE learner_profiles DROP COLUMN full_name;

UPDATE alembic_version SET version_num='0002_universal_ai_config' WHERE alembic_version.version_num = '0003_complete_backend_tables';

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

