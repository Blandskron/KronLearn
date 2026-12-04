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

CREATE INDEX ix_curriculum_reviews_user_ref ON curriculum_reviews (user_ref);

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
    CONSTRAINT uq_user_level_progress UNIQUE (user_ref, level_id), 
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

COMMIT;

