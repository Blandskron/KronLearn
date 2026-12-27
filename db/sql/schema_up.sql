BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001_initial_unified

CREATE TABLE learner_profiles (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    target_topic VARCHAR(255) NOT NULL, 
    age INTEGER, 
    age_band VARCHAR(32) NOT NULL, 
    prior_knowledge_level VARCHAR(32) NOT NULL, 
    pace VARCHAR(32) NOT NULL, 
    language VARCHAR(16) NOT NULL, 
    profile_payload JSON NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_learner_profiles_user_ref ON learner_profiles (user_ref);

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

CREATE TABLE courses (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    profile_id VARCHAR(36), 
    topic VARCHAR(255) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    description TEXT NOT NULL, 
    learning_outcomes JSON NOT NULL, 
    is_catalog_seed BOOLEAN NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(profile_id) REFERENCES learner_profiles (id) ON DELETE SET NULL
);

CREATE INDEX ix_courses_user_ref ON courses (user_ref);

CREATE INDEX ix_courses_topic ON courses (topic);

CREATE TABLE course_modules (
    id VARCHAR(36) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    order_index INTEGER NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    description TEXT NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE
);

CREATE INDEX idx_course_modules_order ON course_modules (course_id, order_index);

CREATE TABLE course_levels (
    id VARCHAR(36) NOT NULL, 
    module_id VARCHAR(36) NOT NULL, 
    rubric_id VARCHAR(36), 
    order_index INTEGER NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    learning_objectives JSON NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(module_id) REFERENCES course_modules (id) ON DELETE CASCADE, 
    FOREIGN KEY(rubric_id) REFERENCES rubrics (id) ON DELETE SET NULL
);

CREATE INDEX idx_course_levels_order ON course_levels (module_id, order_index);

CREATE TABLE course_activities (
    id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(36) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    kind VARCHAR(64) NOT NULL, 
    instructions TEXT NOT NULL, 
    content_markdown TEXT, 
    estimated_minutes INTEGER NOT NULL, 
    extra_metadata JSON NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(level_id) REFERENCES course_levels (id) ON DELETE CASCADE
);

CREATE INDEX ix_course_activities_level_id ON course_activities (level_id);

CREATE TABLE glossary_terms (
    id VARCHAR(36) NOT NULL, 
    course_id VARCHAR(36), 
    topic VARCHAR(255) NOT NULL, 
    term VARCHAR(255) NOT NULL, 
    definition TEXT NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE
);

CREATE INDEX idx_glossary_topic_term ON glossary_terms (topic, term);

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

CREATE TABLE user_activity_progress (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    activity_id VARCHAR(36) NOT NULL, 
    progress_ratio FLOAT NOT NULL, 
    artifacts JSON NOT NULL, 
    notes TEXT, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_user_activity_progress UNIQUE (user_ref, activity_id), 
    FOREIGN KEY(activity_id) REFERENCES course_activities (id) ON DELETE CASCADE
);

CREATE INDEX ix_user_activity_progress_user_ref ON user_activity_progress (user_ref);

CREATE TABLE evaluations (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(36) NOT NULL, 
    rubric_id VARCHAR(36), 
    overall_score FLOAT NOT NULL, 
    objective_met BOOLEAN NOT NULL, 
    signal_payload JSON NOT NULL, 
    evaluated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE, 
    FOREIGN KEY(level_id) REFERENCES course_levels (id) ON DELETE CASCADE, 
    FOREIGN KEY(rubric_id) REFERENCES rubrics (id) ON DELETE SET NULL
);

CREATE INDEX ix_evaluations_user_ref ON evaluations (user_ref);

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

CREATE TABLE outbox_events (
    id VARCHAR(36) NOT NULL, 
    event_type VARCHAR(128) NOT NULL, 
    aggregate_id VARCHAR(128) NOT NULL, 
    trace_id VARCHAR(64), 
    payload JSON NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    processed_at TIMESTAMP WITH TIME ZONE, 
    PRIMARY KEY (id)
);

CREATE INDEX idx_outbox_pending ON outbox_events (status, created_at);

INSERT INTO alembic_version (version_num) VALUES ('0001_initial_unified') RETURNING alembic_version.version_num;

-- Running upgrade 0001_initial_unified -> 0002_universal_ai_config

CREATE TABLE ai_provider_configs (
    id VARCHAR(36) NOT NULL, 
    capability VARCHAR(64) NOT NULL, 
    provider_type VARCHAR(32) NOT NULL, 
    base_url VARCHAR(255), 
    model_name VARCHAR(128) NOT NULL, 
    api_key_env_var VARCHAR(64), 
    is_active BOOLEAN NOT NULL, 
    priority INTEGER NOT NULL, 
    rate_limit_rpm INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX idx_ai_provider_cap_prio ON ai_provider_configs (capability, is_active, priority);

ALTER TABLE courses ADD COLUMN parent_course_id VARCHAR(36);

ALTER TABLE courses ADD COLUMN generation_metadata JSON DEFAULT '{}' NOT NULL;

ALTER TABLE courses ADD CONSTRAINT fk_courses_parent_course_id FOREIGN KEY(parent_course_id) REFERENCES courses (id) ON DELETE SET NULL;

UPDATE alembic_version SET version_num='0002_universal_ai_config' WHERE alembic_version.version_num = '0001_initial_unified';

-- Running upgrade 0002_universal_ai_config -> 0003_complete_backend_tables

ALTER TABLE learner_profiles ADD COLUMN full_name VARCHAR(128);

ALTER TABLE learner_profiles ADD COLUMN country VARCHAR(64);

ALTER TABLE course_levels ALTER COLUMN module_id DROP NOT NULL;

ALTER TABLE course_levels ADD COLUMN course_id VARCHAR(36);

ALTER TABLE course_levels ADD COLUMN passing_threshold FLOAT DEFAULT '70.0' NOT NULL;

CREATE INDEX ix_course_levels_course_id ON course_levels (course_id);

ALTER TABLE course_activities ADD COLUMN course_id VARCHAR(36);

ALTER TABLE course_activities ADD COLUMN topic VARCHAR(255);

ALTER TABLE course_activities ADD COLUMN created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL;

CREATE INDEX ix_course_activities_course_id ON course_activities (course_id);

CREATE INDEX ix_course_activities_topic ON course_activities (topic);

ALTER TABLE evaluations ADD COLUMN module_id VARCHAR(64);

CREATE TABLE diagnostic_scenarios (
    id VARCHAR(36) NOT NULL, 
    profile_id VARCHAR(36) NOT NULL, 
    order_index INTEGER NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    description TEXT NOT NULL, 
    option_a TEXT NOT NULL, 
    option_b TEXT NOT NULL, 
    option_c TEXT NOT NULL, 
    selected_option VARCHAR(4), 
    PRIMARY KEY (id), 
    FOREIGN KEY(profile_id) REFERENCES learner_profiles (id) ON DELETE CASCADE
);

CREATE INDEX ix_diagnostic_scenarios_profile_id ON diagnostic_scenarios (profile_id);

CREATE TABLE course_blueprints (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    profile_id VARCHAR(64) NOT NULL, 
    topic VARCHAR(255) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    blueprint_payload JSON NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_course_blueprints_user_ref ON course_blueprints (user_ref);

CREATE INDEX ix_course_blueprints_topic ON course_blueprints (topic);

CREATE TABLE curriculum_reviews (
    id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(64) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    decision VARCHAR(32) NOT NULL, 
    reviewer_note TEXT, 
    ai_feedback JSON NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_curriculum_reviews_level_id ON curriculum_reviews (level_id);

CREATE TABLE quick_training (
    id VARCHAR(36) NOT NULL, 
    topic VARCHAR(255) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    question TEXT NOT NULL, 
    option_a VARCHAR(500) NOT NULL, 
    option_b VARCHAR(500) NOT NULL, 
    option_c VARCHAR(500) NOT NULL, 
    option_d VARCHAR(500) NOT NULL, 
    correct_option VARCHAR(1) NOT NULL, 
    active BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_quick_training_topic ON quick_training (topic);

CREATE INDEX ix_quick_training_active ON quick_training (active);

CREATE TABLE level_questions (
    id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(36) NOT NULL, 
    prompt TEXT NOT NULL, 
    options JSON NOT NULL, 
    correct_option VARCHAR(4) NOT NULL, 
    explanation TEXT NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(level_id) REFERENCES course_levels (id) ON DELETE CASCADE
);

CREATE INDEX ix_level_questions_level_id ON level_questions (level_id);

CREATE TABLE user_level_progress (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(36) NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    score FLOAT NOT NULL, 
    passed BOOLEAN NOT NULL, 
    feedback TEXT NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_user_lvl_progress UNIQUE (user_ref, level_id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE, 
    FOREIGN KEY(level_id) REFERENCES course_levels (id) ON DELETE CASCADE
);

CREATE INDEX ix_user_level_progress_user_ref ON user_level_progress (user_ref);

CREATE TABLE user_course_completions (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    certificate_code VARCHAR(64), 
    completed_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_user_course_completion UNIQUE (user_ref, course_id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE
);

CREATE INDEX ix_user_course_completions_user_ref ON user_course_completions (user_ref);

CREATE TABLE debate_prompts (
    id VARCHAR(36) NOT NULL, 
    topic VARCHAR(255) NOT NULL, 
    question_text TEXT NOT NULL, 
    active BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_debate_prompts_topic ON debate_prompts (topic);

CREATE TABLE debate_answers (
    id VARCHAR(36) NOT NULL, 
    prompt_id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    author_name VARCHAR(128) NOT NULL, 
    content TEXT NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(prompt_id) REFERENCES debate_prompts (id) ON DELETE CASCADE
);

CREATE INDEX ix_debate_answers_prompt_id ON debate_answers (prompt_id);

CREATE INDEX ix_debate_answers_user_ref ON debate_answers (user_ref);

CREATE TABLE coaching_user_context (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    display_name VARCHAR(128) NOT NULL, 
    current_topic VARCHAR(255) NOT NULL, 
    emotional_state VARCHAR(32) NOT NULL, 
    key_points JSON NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (user_ref)
);

CREATE INDEX ix_coaching_user_context_user_ref ON coaching_user_context (user_ref);

CREATE TABLE coaching_conversation_turns (
    id VARCHAR(36) NOT NULL, 
    context_id VARCHAR(36) NOT NULL, 
    role VARCHAR(16) NOT NULL, 
    content TEXT NOT NULL, 
    emotion VARCHAR(32) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(context_id) REFERENCES coaching_user_context (id) ON DELETE CASCADE
);

CREATE INDEX ix_coaching_conversation_turns_context_id ON coaching_conversation_turns (context_id);

CREATE TABLE coaching_interactions (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    module_id VARCHAR(64), 
    context_type VARCHAR(32) NOT NULL, 
    message TEXT NOT NULL, 
    metadata_json JSON NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_coaching_interactions_user_ref ON coaching_interactions (user_ref);

CREATE INDEX ix_coaching_interactions_module_id ON coaching_interactions (module_id);

CREATE TABLE challenges (
    id VARCHAR(36) NOT NULL, 
    challenger_ref VARCHAR(128) NOT NULL, 
    challenged_ref VARCHAR(128) NOT NULL, 
    topic VARCHAR(255) NOT NULL, 
    course_id VARCHAR(64), 
    level_id VARCHAR(64), 
    message TEXT, 
    status VARCHAR(32) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_challenges_challenger_ref ON challenges (challenger_ref);

CREATE INDEX ix_challenges_challenged_ref ON challenges (challenged_ref);

CREATE TABLE user_points (
    user_ref VARCHAR(128) NOT NULL, 
    total_points INTEGER NOT NULL, 
    last_updated TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (user_ref)
);

CREATE TABLE notifications (
    id BIGSERIAL NOT NULL, 
    user_ref VARCHAR(255) NOT NULL, 
    type VARCHAR(50) NOT NULL, 
    payload JSON NOT NULL, 
    is_read BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_notifications_user_ref ON notifications (user_ref);

CREATE TABLE certificates (
    id SERIAL NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    student_name VARCHAR(255) NOT NULL, 
    course_name VARCHAR(255) NOT NULL, 
    certificate_code VARCHAR(64) NOT NULL, 
    issued_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    pdf_url VARCHAR(512), 
    PRIMARY KEY (id), 
    UNIQUE (certificate_code)
);

CREATE INDEX ix_certificates_user_ref ON certificates (user_ref);

CREATE INDEX ix_certificates_student_name ON certificates (student_name);

CREATE INDEX ix_certificates_course_name ON certificates (course_name);

CREATE UNIQUE INDEX ix_certificates_certificate_code ON certificates (certificate_code);

UPDATE alembic_version SET version_num='0003_complete_backend_tables' WHERE alembic_version.version_num = '0002_universal_ai_config';

-- Running upgrade 0003_complete_backend_tables -> 0004_privacy_consent_records

CREATE TABLE consent_records (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    purpose VARCHAR(64) NOT NULL, 
    policy_version VARCHAR(32) NOT NULL, 
    legal_basis VARCHAR(64) NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    evidence_hash VARCHAR(128), 
    granted_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    revoked_at TIMESTAMP WITH TIME ZONE, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_consent_records_user_ref ON consent_records (user_ref);

CREATE INDEX idx_consent_user_purpose ON consent_records (user_ref, purpose, status);

UPDATE alembic_version SET version_num='0004_privacy_consent_records' WHERE alembic_version.version_num = '0003_complete_backend_tables';

-- Running upgrade 0004_privacy_consent_records -> 0005_privacy_dsar_requests

CREATE TABLE dsar_requests (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    request_type VARCHAR(32) NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    requested_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    completed_at TIMESTAMP WITH TIME ZONE, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_dsar_requests_user_ref ON dsar_requests (user_ref);

CREATE INDEX idx_dsar_user_type ON dsar_requests (user_ref, request_type, status);

UPDATE alembic_version SET version_num='0005_privacy_dsar_requests' WHERE alembic_version.version_num = '0004_privacy_consent_records';

-- Running upgrade 0005_privacy_dsar_requests -> 0006_privacy_audit_logs

CREATE TABLE privacy_audit_logs (
    id VARCHAR(36) NOT NULL, 
    actor_ref_hash VARCHAR(64) NOT NULL, 
    action VARCHAR(64) NOT NULL, 
    resource_type VARCHAR(64) NOT NULL, 
    trace_id VARCHAR(64), 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_privacy_audit_logs_actor_ref_hash ON privacy_audit_logs (actor_ref_hash);

CREATE INDEX idx_privacy_audit_action ON privacy_audit_logs (action, created_at);

UPDATE alembic_version SET version_num='0006_privacy_audit_logs' WHERE alembic_version.version_num = '0005_privacy_dsar_requests';

-- Running upgrade 0006_privacy_audit_logs -> 0007_activities_flashcards

CREATE INDEX ix_course_activities_course_level ON course_activities (course_id, level_id);

ALTER TABLE glossary_terms ADD CONSTRAINT uq_glossary_topic_term UNIQUE (topic, term);

CREATE TABLE user_flashcard_progress (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    term_id VARCHAR(36) NOT NULL, 
    repetitions INTEGER DEFAULT '0' NOT NULL, 
    interval_days INTEGER DEFAULT '0' NOT NULL, 
    ease_factor FLOAT DEFAULT '2.5' NOT NULL, 
    next_review_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_user_flashcard_progress UNIQUE (user_ref, term_id), 
    FOREIGN KEY(term_id) REFERENCES glossary_terms (id) ON DELETE CASCADE
);

CREATE INDEX ix_user_flashcard_progress_user_ref ON user_flashcard_progress (user_ref);

CREATE INDEX ix_user_flashcard_progress_next_review ON user_flashcard_progress (user_ref, next_review_at);

UPDATE alembic_version SET version_num='0007_activities_flashcards' WHERE alembic_version.version_num = '0006_privacy_audit_logs';

-- Running upgrade 0007_activities_flashcards -> 0008_cert_credentials_audit

CREATE TABLE certificate_credentials (
    id SERIAL NOT NULL, 
    certificate_id INTEGER NOT NULL, 
    certificate_code VARCHAR(64) NOT NULL, 
    idempotency_key VARCHAR(128), 
    certificate_type VARCHAR(32) DEFAULT 'completion' NOT NULL, 
    discipline VARCHAR(128), 
    difficulty_level VARCHAR(64), 
    language VARCHAR(8) DEFAULT 'es' NOT NULL, 
    course_id VARCHAR(64), 
    course_version VARCHAR(32), 
    rubric_id VARCHAR(64), 
    rubric_version VARCHAR(32), 
    evaluation_score FLOAT, 
    duration_hours FLOAT, 
    competencies_json TEXT DEFAULT '[]' NOT NULL, 
    issuer_name VARCHAR(128) DEFAULT 'KronLearn · BLANDSKRON' NOT NULL, 
    template_version VARCHAR(32) DEFAULT '2.0.0' NOT NULL, 
    status VARCHAR(24) DEFAULT 'valid' NOT NULL, 
    revoked_at TIMESTAMP WITH TIME ZONE, 
    revocation_reason VARCHAR(512), 
    expires_at TIMESTAMP WITH TIME ZONE, 
    integrity_sha256 VARCHAR(64), 
    pdf_sha256 VARCHAR(64), 
    signature_hmac VARCHAR(128), 
    credential_snapshot_json TEXT, 
    PRIMARY KEY (id), 
    UNIQUE (certificate_id), 
    FOREIGN KEY(certificate_id) REFERENCES certificates (id) ON DELETE CASCADE, 
    UNIQUE (certificate_code), 
    UNIQUE (idempotency_key)
);

CREATE UNIQUE INDEX ix_certificate_credentials_code ON certificate_credentials (certificate_code);

CREATE UNIQUE INDEX ix_certificate_credentials_idempotency_key ON certificate_credentials (idempotency_key);

CREATE INDEX ix_certificate_credentials_course_id ON certificate_credentials (course_id);

CREATE INDEX ix_certificate_credentials_status ON certificate_credentials (status);

CREATE TABLE certificate_audit_events (
    id SERIAL NOT NULL, 
    certificate_code VARCHAR(64) NOT NULL, 
    event_type VARCHAR(32) NOT NULL, 
    actor_ref VARCHAR(128), 
    detail VARCHAR(512), 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_certificate_audit_events_code ON certificate_audit_events (certificate_code);

CREATE INDEX ix_certificate_audit_events_type ON certificate_audit_events (event_type);

CREATE INDEX idx_cert_audit_code_created ON certificate_audit_events (certificate_code, created_at);

UPDATE alembic_version SET version_num='0008_cert_credentials_audit' WHERE alembic_version.version_num = '0007_activities_flashcards';

-- Running upgrade 0008_cert_credentials_audit -> 0009_challenge_duel_scores

CREATE INDEX ix_challenges_created_at ON challenges (created_at);

CREATE INDEX ix_challenges_status ON challenges (status);

CREATE TABLE challenge_duel_scores (
    id VARCHAR(36) NOT NULL, 
    challenge_id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    pseudonym_handle VARCHAR(128) NOT NULL, 
    correct_answers INTEGER NOT NULL, 
    total_questions INTEGER NOT NULL, 
    accuracy FLOAT NOT NULL, 
    submitted_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_challenge_duel_scores_challenge_user UNIQUE (challenge_id, user_ref), 
    CONSTRAINT ck_challenge_duel_scores_bounds CHECK (correct_answers >= 0 AND total_questions >= 1), 
    FOREIGN KEY(challenge_id) REFERENCES challenges (id) ON DELETE CASCADE
);

CREATE INDEX ix_challenge_duel_scores_challenge_id ON challenge_duel_scores (challenge_id);

CREATE INDEX ix_challenge_duel_scores_user_ref ON challenge_duel_scores (user_ref);

CREATE INDEX ix_challenge_duel_scores_pseudonym_handle ON challenge_duel_scores (pseudonym_handle);

CREATE INDEX ix_challenge_duel_scores_submitted_at ON challenge_duel_scores (submitted_at);

UPDATE alembic_version SET version_num='0009_challenge_duel_scores' WHERE alembic_version.version_num = '0008_cert_credentials_audit';

-- Running upgrade 0009_challenge_duel_scores -> 0010_curriculum_reviews_user_ref

CREATE INDEX ix_curriculum_reviews_user_ref ON curriculum_reviews (user_ref);

UPDATE alembic_version SET version_num='0010_curriculum_reviews_user_ref' WHERE alembic_version.version_num = '0009_challenge_duel_scores';

-- Running upgrade 0010_curriculum_reviews_user_ref -> 0011_eval_appeals_peer_reviews

ALTER TABLE evaluations DROP CONSTRAINT IF EXISTS evaluations_course_id_fkey;

ALTER TABLE evaluations DROP CONSTRAINT IF EXISTS evaluations_level_id_fkey;

ALTER TABLE evaluations DROP CONSTRAINT IF EXISTS evaluations_rubric_id_fkey;

ALTER TABLE evaluations ALTER COLUMN course_id TYPE VARCHAR(64);

ALTER TABLE evaluations ALTER COLUMN course_id SET NOT NULL;

ALTER TABLE evaluations ALTER COLUMN level_id TYPE VARCHAR(64);

ALTER TABLE evaluations ALTER COLUMN level_id SET NOT NULL;

ALTER TABLE evaluations ALTER COLUMN rubric_id TYPE VARCHAR(64);

ALTER TABLE evaluations ALTER COLUMN rubric_id DROP NOT NULL;

CREATE INDEX IF NOT EXISTS ix_evaluations_course_id ON evaluations (course_id);

CREATE TABLE evaluation_appeals (
    id VARCHAR(36) NOT NULL, 
    evaluation_id VARCHAR(64) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    reason TEXT NOT NULL, 
    status VARCHAR(32) DEFAULT 'queued_for_human_review' NOT NULL, 
    reviewer_ref VARCHAR(128), 
    resolution_note TEXT, 
    resolved_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_evaluation_appeals_evaluation_id ON evaluation_appeals (evaluation_id);

CREATE INDEX ix_evaluation_appeals_user_ref ON evaluation_appeals (user_ref);

CREATE TABLE peer_reviews (
    id VARCHAR(36) NOT NULL, 
    evaluation_id VARCHAR(64) NOT NULL, 
    reviewer_ref VARCHAR(128) NOT NULL, 
    clarity_score FLOAT NOT NULL, 
    depth_score FLOAT NOT NULL, 
    overall_score FLOAT NOT NULL, 
    feedback TEXT NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_peer_reviews_evaluation_id ON peer_reviews (evaluation_id);

CREATE INDEX ix_peer_reviews_reviewer_ref ON peer_reviews (reviewer_ref);

UPDATE alembic_version SET version_num='0011_eval_appeals_peer_reviews' WHERE alembic_version.version_num = '0010_curriculum_reviews_user_ref';

-- Running upgrade 0011_eval_appeals_peer_reviews -> 0012_points_ledger

CREATE TABLE points_transactions (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    delta_requested INTEGER NOT NULL, 
    delta_applied INTEGER NOT NULL, 
    balance_after INTEGER NOT NULL, 
    source VARCHAR(32) NOT NULL, 
    source_ref VARCHAR(128), 
    reason VARCHAR(255) DEFAULT '' NOT NULL, 
    issuer_service VARCHAR(64) NOT NULL, 
    actor_ref VARCHAR(128), 
    idempotency_key VARCHAR(128), 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_points_transactions_issuer_user_key UNIQUE (issuer_service, user_ref, idempotency_key), 
    CONSTRAINT ck_points_transactions_balance_non_negative CHECK (balance_after >= 0)
);

CREATE INDEX ix_points_transactions_user_created ON points_transactions (user_ref, created_at);

CREATE INDEX ix_user_points_ranking ON user_points (total_points DESC, user_ref);

INSERT INTO points_transactions (
    id, user_ref, delta_requested, delta_applied, balance_after, source, source_ref,
    reason, issuer_service, actor_ref, idempotency_key, created_at
)
SELECT CAST(gen_random_uuid() AS VARCHAR(36)), user_ref, total_points, total_points, total_points, 'migration', NULL,
       'Saldo de apertura al crear el ledger', 'migration', NULL, 'opening-balance', last_updated
FROM user_points
WHERE total_points <> 0;

UPDATE alembic_version SET version_num='0012_points_ledger' WHERE alembic_version.version_num = '0011_eval_appeals_peer_reviews';

-- Running upgrade 0012_points_ledger -> 0013_gamification_progress

CREATE TABLE user_streaks (
    user_ref VARCHAR(128) NOT NULL, 
    current_streak INTEGER DEFAULT '0' NOT NULL, 
    longest_streak INTEGER DEFAULT '0' NOT NULL, 
    last_study_date DATE, 
    freezes_available INTEGER DEFAULT '1' NOT NULL, 
    timezone VARCHAR(64) DEFAULT 'UTC' NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (user_ref), 
    CONSTRAINT ck_user_streaks_current_non_negative CHECK (current_streak >= 0), 
    CONSTRAINT ck_user_streaks_longest_gte_current CHECK (longest_streak >= current_streak), 
    CONSTRAINT ck_user_streaks_freezes_non_negative CHECK (freezes_available >= 0)
);

CREATE TABLE user_study_days (
    user_ref VARCHAR(128) NOT NULL, 
    study_date DATE NOT NULL, 
    first_source VARCHAR(32) NOT NULL, 
    first_source_ref VARCHAR(128), 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (user_ref, study_date)
);

CREATE TABLE user_badges (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    badge_code VARCHAR(64) NOT NULL, 
    awarded_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    source_transaction_id VARCHAR(36), 
    PRIMARY KEY (id), 
    CONSTRAINT uq_user_badges_user_code UNIQUE (user_ref, badge_code), 
    FOREIGN KEY(source_transaction_id) REFERENCES points_transactions (id) ON DELETE SET NULL
);

INSERT INTO user_badges (id, user_ref, badge_code, awarded_at, source_transaction_id)
SELECT CAST(gen_random_uuid() AS VARCHAR(36)), user_ref, NULL, last_updated, NULL
FROM user_points
WHERE total_points >= NULL;

INSERT INTO user_badges (id, user_ref, badge_code, awarded_at, source_transaction_id)
SELECT CAST(gen_random_uuid() AS VARCHAR(36)), user_ref, NULL, last_updated, NULL
FROM user_points
WHERE total_points >= NULL;

INSERT INTO user_badges (id, user_ref, badge_code, awarded_at, source_transaction_id)
SELECT CAST(gen_random_uuid() AS VARCHAR(36)), user_ref, NULL, last_updated, NULL
FROM user_points
WHERE total_points >= NULL;

INSERT INTO user_badges (id, user_ref, badge_code, awarded_at, source_transaction_id)
SELECT CAST(gen_random_uuid() AS VARCHAR(36)), user_ref, NULL, last_updated, NULL
FROM user_points
WHERE total_points >= NULL;

UPDATE alembic_version SET version_num='0013_gamification_progress' WHERE alembic_version.version_num = '0012_points_ledger';

-- Running upgrade 0013_gamification_progress -> 0014_gamification_privacy_abuse

ALTER TABLE user_points ADD COLUMN hidden_from_leaderboard BOOLEAN DEFAULT false NOT NULL;

CREATE TABLE points_award_rejections (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    issuer_service VARCHAR(64) NOT NULL, 
    source VARCHAR(32) NOT NULL, 
    points INTEGER NOT NULL, 
    idempotency_key VARCHAR(128), 
    reason VARCHAR(64) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_points_award_rejections_issuer_created ON points_award_rejections (issuer_service, created_at);

CREATE INDEX ix_points_award_rejections_user ON points_award_rejections (user_ref);

UPDATE alembic_version SET version_num='0014_gamification_privacy_abuse' WHERE alembic_version.version_num = '0013_gamification_progress';

-- Running upgrade 0014_gamification_privacy_abuse -> 0015_profile_status_outbox

ALTER TABLE learner_profiles ADD COLUMN status VARCHAR(16) DEFAULT 'draft' NOT NULL;

UPDATE learner_profiles SET status = 'diagnosed' WHERE id IN (SELECT DISTINCT profile_id FROM diagnostic_scenarios WHERE selected_option IS NOT NULL);

DELETE FROM outbox_events WHERE event_type LIKE 'profile.%';

UPDATE alembic_version SET version_num='0015_profile_status_outbox' WHERE alembic_version.version_num = '0014_gamification_privacy_abuse';

-- Running upgrade 0015_profile_status_outbox -> 0016_drop_orphan_tables

DROP INDEX ix_ai_traces_agent_name;

DROP INDEX ix_ai_traces_trace_id;

DROP TABLE ai_traces;

DROP INDEX ix_user_course_progress_user_ref;

DROP TABLE user_course_progress;

UPDATE alembic_version SET version_num='0016_drop_orphan_tables' WHERE alembic_version.version_num = '0015_profile_status_outbox';

-- Running upgrade 0016_drop_orphan_tables -> 0017_level_question_integrity

UPDATE alembic_version SET version_num='0017_level_question_integrity' WHERE alembic_version.version_num = '0016_drop_orphan_tables';

-- Running upgrade 0017_level_question_integrity -> 0018_learning_paths_consistency

ALTER TABLE course_levels ADD CONSTRAINT uq_course_levels_course_order UNIQUE (course_id, order_index);

UPDATE user_level_progress SET status = 'passed' WHERE status = 'completed' OR passed = TRUE;

UPDATE user_level_progress SET status = 'in_progress' WHERE status NOT IN ('passed', 'in_progress');

ALTER TABLE user_level_progress ADD CONSTRAINT ck_user_level_progress_status CHECK (status IN ('in_progress', 'passed'));

CREATE TABLE level_attempts (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(36) NOT NULL, 
    score FLOAT NOT NULL, 
    passed BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE, 
    FOREIGN KEY(level_id) REFERENCES course_levels (id) ON DELETE CASCADE
);

CREATE INDEX ix_level_attempts_user_level_created ON level_attempts (user_ref, level_id, created_at);

ALTER TABLE courses ADD COLUMN sync_status VARCHAR(16) DEFAULT 'synced' NOT NULL;

ALTER TABLE course_levels DROP CONSTRAINT IF EXISTS course_levels_rubric_id_fkey;

DROP INDEX ix_rubric_criteria_rubric_id;

DROP TABLE rubric_criteria;

DROP TABLE rubrics;

UPDATE alembic_version SET version_num='0018_learning_paths_consistency' WHERE alembic_version.version_num = '0017_level_question_integrity';

-- Running upgrade 0018_learning_paths_consistency -> 0019_learning_paths_catalog

CREATE TABLE catalog_courses (
    id VARCHAR(36) NOT NULL, 
    owner_ref VARCHAR(128) NOT NULL, 
    topic VARCHAR(255) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    description TEXT NOT NULL, 
    status VARCHAR(16) NOT NULL, 
    draft JSON NOT NULL, 
    published_version INTEGER, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_catalog_courses_status CHECK (status IN ('draft', 'published', 'archived'))
);

CREATE INDEX ix_catalog_courses_owner_ref ON catalog_courses (owner_ref);

CREATE TABLE catalog_course_versions (
    id VARCHAR(36) NOT NULL, 
    catalog_course_id VARCHAR(36) NOT NULL, 
    version INTEGER NOT NULL, 
    content JSON NOT NULL, 
    published_by VARCHAR(128) NOT NULL, 
    published_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_catalog_course_versions UNIQUE (catalog_course_id, version), 
    FOREIGN KEY(catalog_course_id) REFERENCES catalog_courses (id) ON DELETE CASCADE
);

CREATE TABLE catalog_enrollments (
    id VARCHAR(36) NOT NULL, 
    catalog_course_id VARCHAR(36) NOT NULL, 
    version INTEGER NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_catalog_enrollments_user UNIQUE (catalog_course_id, user_ref), 
    CONSTRAINT uq_catalog_enrollments_course UNIQUE (course_id), 
    FOREIGN KEY(catalog_course_id) REFERENCES catalog_courses (id) ON DELETE CASCADE, 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE
);

CREATE INDEX ix_catalog_enrollments_catalog_course_id ON catalog_enrollments (catalog_course_id);

CREATE INDEX ix_catalog_enrollments_user_ref ON catalog_enrollments (user_ref);

CREATE TABLE certificate_reviews (
    id VARCHAR(36) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    catalog_course_id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    student_name VARCHAR(255) NOT NULL, 
    average_score FLOAT NOT NULL, 
    status VARCHAR(16) NOT NULL, 
    note TEXT NOT NULL, 
    reviewer_ref VARCHAR(128), 
    certificate_code VARCHAR(64), 
    requested_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    decided_at TIMESTAMP WITH TIME ZONE, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_certificate_reviews_status CHECK (status IN ('pending', 'approved', 'rejected')), 
    CONSTRAINT uq_certificate_reviews_course UNIQUE (course_id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE, 
    FOREIGN KEY(catalog_course_id) REFERENCES catalog_courses (id) ON DELETE CASCADE
);

CREATE INDEX ix_certificate_reviews_user_ref ON certificate_reviews (user_ref);

CREATE INDEX ix_certificate_reviews_catalog_status ON certificate_reviews (catalog_course_id, status);

UPDATE alembic_version SET version_num='0019_learning_paths_catalog' WHERE alembic_version.version_num = '0018_learning_paths_consistency';

-- Running upgrade 0019_learning_paths_catalog -> 0020_notifications_reliability

ALTER TABLE notifications ADD COLUMN issuer VARCHAR(64);

ALTER TABLE notifications ADD COLUMN idempotency_key VARCHAR(128);

ALTER TABLE notifications ADD COLUMN read_at TIMESTAMP WITH TIME ZONE;

ALTER TABLE notifications ALTER COLUMN user_ref TYPE VARCHAR(128);

ALTER TABLE notifications ALTER COLUMN is_read SET DEFAULT false;

ALTER TABLE notifications ALTER COLUMN created_at SET DEFAULT now();

DROP INDEX ix_notifications_user_ref;

CREATE INDEX ix_notifications_user_read_created ON notifications (user_ref, is_read, created_at);

CREATE UNIQUE INDEX uq_notifications_issuer_user_idempotency ON notifications (issuer, user_ref, idempotency_key);

UPDATE alembic_version SET version_num='0020_notifications_reliability' WHERE alembic_version.version_num = '0019_learning_paths_catalog';

-- Running upgrade 0020_notifications_reliability -> 0021_kroniam_user_identities

CREATE TABLE user_identities (
    id VARCHAR(36) NOT NULL, 
    issuer VARCHAR(255) NOT NULL, 
    subject VARCHAR(128) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    organization_id VARCHAR(128), 
    legacy_user_ref VARCHAR(128), 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_user_identities_issuer_subject UNIQUE (issuer, subject), 
    CONSTRAINT uq_user_identities_user_ref UNIQUE (user_ref), 
    CONSTRAINT uq_user_identities_legacy_user_ref UNIQUE (legacy_user_ref)
);

CREATE INDEX ix_user_identities_org ON user_identities (organization_id);

UPDATE alembic_version SET version_num='0021_kroniam_user_identities' WHERE alembic_version.version_num = '0020_notifications_reliability';

COMMIT;

