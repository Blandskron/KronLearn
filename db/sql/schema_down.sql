BEGIN;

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

COMMIT;

